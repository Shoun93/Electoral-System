"""Đối soát ngoại tuyến một bản export sổ cái: tính lại gốc Merkle và độ phủ của từng lô (B05, A-AC-13).

    python modules/blockchain-ledger/tools/reconcile_ledger.py <export.json> <report.json> [--max-bytes N]

Export lớn hơn N byte (mặc định 100 MiB) bị từ chối, không đọc hết.

Mã thoát: 0 = khớp; 1 = có sai lệch, xem report; 2 = đầu vào hoặc đường dẫn không dùng được, không ghi report.

Export schema v1 chỉ chứa public state, value đã giải mã JSON:
  {"schema_version": 1, "key_count": <số khóa trong state>, "state": {<key>: <value>},
   "history": {"batch:<batchID>": [<mọi giá trị khóa từng có, cũ trước>]}}

Định dạng là bản ghi mà main.go hiện ghi (ballotcommit, refowner, expectedset, batch, refbatch, model). Gốc Merkle
tính trên refs của từng set và từng lô theo đúng thứ tự đã lưu, không bao giờ sắp xếp lại và không lấy từ
fabric_batch.json. Report chỉ chép ID đúng dạng, hash 64 hex và trạng thái đã biết, còn lại là <invalid>; không chép
MSP, recorderHash, approverHash, approvalTxId hay CID.

Giới hạn: CLEAN không có nghĩa là set đã đóng hay đã chia lô hết. Không kiểm giới hạn 100 ref/set và 20 ref/lô vì
chỉ là giá trị thử tổng hợp. CLOSED, SUPERSEDED và đề xuất thay thế chờ B03: hiện bị báo lệch. Công cụ tin bản
export: ai sửa được cả state lẫn history thì qua được. approvalTxId chỉ kiểm là khác rỗng, vì stub test không ghi
mã giao dịch thật. Mới kiểm bằng mẫu tổng hợp; bản export Fabric thật: NOT RUN.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ballot-validation-ai", "src"))

import merkle  # noqa: E402

MAX_BYTES = 100 * 1024 * 1024
PRIVATE_KEYS = ("ballotpriv", "imgidx")          # không bao giờ được có trong public state
# Đúng các trường chaincode ghi. Thiếu hay sai kiểu: từ chối. Thừa: dấu hiệu dữ liệu riêng tư lọt ra public state.
FIELDS = {"ballotcommit": {"commit": str, "recorder": str},
          "expectedset": {"setId": str, "refs": list, "count": int, "root": str, "status": str, "recorderHash": str,
                          "approverHash": str, "approvalTxId": str, "supersedes": str, "reasonCode": str},
          "batch": {"batchId": str, "setId": str, "refs": list, "count": int, "root": str, "recorderHash": str},
          "model": {"modelSha256": str, "manifestSha256": str, "recorder": str}}
RECORDERS = {"ballotcommit": "Org2MSP", "model": "Org1MSP"}       # MSP mà main.go ghi
LINKS = ("refowner", "refbatch")                   # giá trị là một chuỗi
STATUSES = ("PROPOSED", "LOCKED", "REJECTED")
HASH = re.compile(r"[0-9a-f]{64}")
SET_ID, BATCH_ID = re.compile(r"set_[0-9a-f]{32}"), re.compile(r"batch_[0-9a-f]{32}")
FORMATS = {"set_id": SET_ID, "batch_id": BATCH_ID, "ref": HASH, "recorded": HASH, "recomputed": HASH,
           "status": re.compile("|".join(STATUSES))}


def shown(field, value):
    """Chỉ chép chuỗi đúng dạng. Giá trị khác có thể là CID bị chèn vào sổ."""
    if type(value) is int and not 0 <= value <= 9999:
        return "<invalid>"
    if isinstance(value, str) and field in FORMATS and not FORMATS[field].fullmatch(value):
        return "<invalid>"
    return value


class BadExport(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise BadExport(message)


def unique_keys(pairs):
    need(len(dict(pairs)) == len(pairs), "khóa JSON bị lặp")
    return dict(pairs)


def no_constant(_):
    raise BadExport("NaN và Infinity không hợp lệ")


def load(data):
    """Trả về (state chia theo tiền tố khóa, history, sai lệch đã thấy). Lỗi định dạng: BadExport, không chép giá trị."""
    try:
        export = json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys, parse_constant=no_constant)
    except BadExport:
        raise
    except (ValueError, RecursionError):
        raise BadExport("không phải JSON UTF-8 hoàn chỉnh") from None
    need(isinstance(export, dict), "export phải là một object")
    need(set(export) <= {"schema_version", "key_count", "state", "history"}, "export có trường lạ")
    need(type(export.get("schema_version")) is int and export["schema_version"] == 1, "schema_version phải là số nguyên 1")
    state, history = export.get("state"), export.get("history")
    need(isinstance(state, dict) and isinstance(history, dict), "thiếu state hoặc history")
    need(all(key.startswith("batch:") for key in history), "history chỉ được có khóa batch:")
    need(type(export.get("key_count")) is int and export["key_count"] == len(state),
         "key_count khác số khóa trong state: export thiếu hoặc thừa dữ liệu")
    tables = {name: {} for name in (*FIELDS, *LINKS)}
    found = []
    for key, value in state.items():
        prefix, colon, name = key.partition(":")
        if not colon or prefix not in tables:
            found.append({"kind": "unknown_key", "prefix": prefix if prefix in PRIVATE_KEYS else "other"})
            continue
        if prefix in LINKS:
            need(isinstance(value, str), f"giá trị {prefix} phải là chuỗi")
        for field, kind in FIELDS.get(prefix, {}).items():
            need(isinstance(value, dict) and type(value.get(field)) is kind, f"{prefix} thiếu trường {field} hoặc sai kiểu")
            need(kind is not list or all(isinstance(r, str) for r in value[field]), "refs phải là danh sách chuỗi")
        tables[prefix][name] = value
    return tables, history, found


def reconcile(tables, history, found):
    ballots, sets, batches, models, owners, batch_of_ref = (tables[k] for k in (*FIELDS, *LINKS))

    def bad(kind, **where):
        found.append({"kind": kind, **{k: [shown(k[:-1], x) for x in v] if isinstance(v, list) else shown(k, v)
                                       for k, v in where.items()}})

    for prefix, id_field in (("ballotcommit", "ref"), ("expectedset", "set_id"), ("batch", "batch_id"),
                             ("model", None)):
        for name, rec in tables[prefix].items():
            if rec.keys() - FIELDS[prefix].keys():
                bad("unexpected_field", prefix=prefix, **({id_field: name} if id_field else {}))

    def check_refs(rec, **where):
        """Kiểm refs, count, root của một set hay lô; trả về gốc tính lại theo đúng thứ tự đã lưu."""
        refs, root = rec["refs"], None
        if any(a >= b for a, b in zip(refs, refs[1:])):
            bad("ref_order", **where)
        if len(set(refs)) < len(refs):
            bad("duplicate_ref", **where)
        if rec["count"] != len(refs):
            bad("count", **where, recorded=rec["count"], recomputed=len(refs))
        if refs:
            try:
                root = merkle.root(refs)
            except ValueError:
                bad("bad_ref", **where)
            else:
                if rec["root"] != root:
                    bad("root", **where, recorded=rec["root"], recomputed=root)
        return root

    def need_ballots(refs, **where):
        for ref in refs:
            if ref not in ballots:
                bad("missing_ballotcommit", **where, ref=ref)

    for commit, rec in ballots.items():
        if not HASH.fullmatch(commit):
            bad("id_format", ref=commit)
        if rec["commit"] != commit:
            bad("record_key", ref=commit)
        if rec["recorder"] != RECORDERS["ballotcommit"]:
            bad("recorder", ref=commit)

    for model_sha, rec in models.items():
        if not HASH.fullmatch(model_sha):
            bad("id_format", prefix="model")
        if rec["modelSha256"] != model_sha:
            bad("record_key", prefix="model")
        if not HASH.fullmatch(rec["manifestSha256"]):
            bad("bad_hash", prefix="model")
        if rec["recorder"] != RECORDERS["model"]:
            bad("recorder", prefix="model")

    active = {set_id: rec for set_id, rec in sets.items() if rec["status"] != "REJECTED"}
    sets_of_ref = {}
    for set_id, rec in sets.items():
        where = {"set_id": set_id}
        if not SET_ID.fullmatch(set_id):
            bad("id_format", **where)
        if rec["setId"] != set_id:
            bad("record_key", **where)
        if rec["status"] not in STATUSES:
            bad("set_status", **where)
        if not rec["refs"]:
            bad("empty_set", **where)
        check_refs(rec, **where)
        approver = rec["approverHash"]
        if rec["status"] == "LOCKED":
            approved = HASH.fullmatch(approver) and approver != rec["recorderHash"] and rec["approvalTxId"]
        else:
            approved = not approver and not rec["approvalTxId"]
        if not (HASH.fullmatch(rec["recorderHash"]) and approved):
            bad("approval", **where)
        if rec["supersedes"] or rec["reasonCode"]:
            bad("reserved_field", **where)
        if rec["status"] == "LOCKED":
            need_ballots(rec["refs"], **where)
        if set_id in active:
            for ref in set(rec["refs"]):
                sets_of_ref.setdefault(ref, []).append(set_id)
                if owners.get(ref) != set_id:
                    bad("refowner", set_id=set_id, ref=ref)
    for ref, in_sets in sets_of_ref.items():
        if len(in_sets) > 1:
            bad("ref_in_several_sets", ref=ref, set_ids=sorted(in_sets))
    for ref, set_id in owners.items():
        if set_id not in active or ref not in active[set_id]["refs"]:
            bad("refowner", set_id=set_id, ref=ref)

    for key in history:                                          # lô từng tồn tại nhưng không còn trong state
        if key[len("batch:"):] not in batches:
            bad("history", batch_id=key[len("batch:"):])

    report, batches_of_ref, covered = [], {}, {}
    for batch_id, rec in sorted(batches.items()):
        set_id, refs, where = rec["setId"], rec["refs"], {"batch_id": batch_id}
        if not BATCH_ID.fullmatch(batch_id):
            bad("id_format", **where)
        if rec["batchId"] != batch_id:
            bad("record_key", **where)
        # Bản ghi lô chỉ được ghi đúng một lần. So bằng JSON vì trong Python 5 == 5.0 và 1 == True.
        if json.dumps(history.get("batch:" + batch_id), sort_keys=True) != json.dumps([rec], sort_keys=True):
            bad("history", **where)
        if not refs:
            bad("empty_batch", **where)
        root = check_refs(rec, **where)
        if not HASH.fullmatch(rec["recorderHash"]):
            bad("approval", **where)
        need_ballots(refs, **where)
        if set_id not in sets:
            bad("missing_set", **where, set_id=set_id)
        else:
            expected = sets[set_id]["refs"]
            if sets[set_id]["status"] != "LOCKED":
                bad("set_not_locked", **where, set_id=set_id)
            outside = [ref for ref in refs if ref not in expected]
            for ref in outside:
                bad("ref_not_in_set", **where, ref=ref)
            if refs and not outside:
                i = expected.index(refs[0])
                if expected[i:i + len(refs)] != refs:
                    bad("not_contiguous", **where)
        covered.setdefault(set_id, set()).update(refs)
        for ref in set(refs):
            batches_of_ref.setdefault(ref, []).append(batch_id)
            if batch_of_ref.get(ref) != batch_id:
                bad("refbatch", **where, ref=ref)
        report.append({"batch_id": shown("batch_id", batch_id), "set_id": shown("set_id", set_id), "count": shown("count", rec["count"]),
                       "recorded_root": shown("recorded", rec["root"]), "recomputed_root": root})
    for ref, in_batches in batches_of_ref.items():
        if len(in_batches) > 1:
            bad("ref_in_several_batches", ref=ref, batch_ids=in_batches)
    for ref, batch_id in batch_of_ref.items():
        if batch_id not in batches or ref not in batches[batch_id]["refs"]:
            bad("refbatch", batch_id=batch_id, ref=ref)

    return {"report_version": 2, "result": "MISMATCH" if found else "CLEAN",
            "mismatches": sorted(found, key=lambda m: json.dumps(m, sort_keys=True)), "batches": report,
            # Không phải sai lệch, nhưng người đọc cần biết phần nào của sổ chưa nằm trong lô nào.
            "sets": [{"set_id": shown("set_id", s), "status": shown("status", r["status"]), "count": shown("count", r["count"]),
                      "refs_in_batches": len(covered.get(s, set()) & set(r["refs"]))} for s, r in sorted(active.items())],
            "sets_without_batch": [shown("set_id", s) for s in sorted(active) if s not in covered],
            "ballots_outside_sets": sum(c not in sets_of_ref for c in ballots)}


def read_limited(path, limit):
    """Đọc theo khúc và dừng ngay khi vượt limit byte."""
    data = bytearray()
    with open(path, "rb") as f:
        while len(data) <= limit:
            chunk = f.read(min(1 << 20, limit + 1 - len(data)))
            if not chunk:
                return data
            data += chunk
    raise BadExport(f"export lớn hơn --max-bytes {limit}")


def main(argv):
    limit = MAX_BYTES
    if "--max-bytes" in argv:
        i = argv.index("--max-bytes")
        value, argv = "".join(argv[i + 1:i + 2]), argv[:i] + argv[i + 2:]
        limit = int(value) if re.fullmatch(r"[1-9][0-9]{0,17}", value) else None
    if len(argv) != 2 or limit is None:
        print("usage: reconcile_ledger.py <export.json> <report.json> [--max-bytes N]", file=sys.stderr)
        return 2
    try:
        data = read_limited(argv[0], limit)
        digest = hashlib.sha256(data).hexdigest()
        report = {**reconcile(*load(data)), "input_sha256": digest}
        out = (json.dumps(report, indent=1, sort_keys=True) + "\n").encode()
        # Trên Windows mode "x" đi xuyên qua symlink trỏ vào chỗ chưa có file, nên kiểm tên trước.
        if os.path.lexists(argv[1]):
            raise FileExistsError(f"report đã tồn tại, không ghi đè: {argv[1]}")
        f = open(argv[1], "xb")                                  # "x": không ghi đè report cũ hay chính export
        try:
            with f:
                f.write(out)
        except OSError:
            os.remove(argv[1])                                   # file mới tạo, ghi dở: không để lại report
            raise
    except (BadExport, OSError) as e:
        print(f"NOT RECONCILED: {e}", file=sys.stderr)
        return 2
    print(f"{report['result']} mismatches={len(report['mismatches'])} "
          f"input_sha256={digest} output_sha256={hashlib.sha256(out).hexdigest()}")
    return 1 if report["mismatches"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    sys.exit(main(sys.argv[1:]))
