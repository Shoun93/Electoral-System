"""Đối soát ngoại tuyến một bản export sổ cái: tính lại gốc Merkle và độ phủ của từng lô (B05, A-AC-13).

    python modules/blockchain-ledger/tools/reconcile_ledger.py <export.json> <report.json>

Mã thoát: 0 = khớp; 1 = có sai lệch, xem report; 2 = đầu vào hoặc đường dẫn không dùng được, không ghi report.

Export schema v1 chỉ chứa public state, value đã giải mã JSON:
  {"schema_version": 1, "key_count": <số khóa trong state>, "state": {<key>: <value>},
   "history": {"batch:<batchID>": [<mọi giá trị khóa từng có, cũ trước>]}}

Refs lấy từ expectedset theo đúng thứ tự đã lưu, không bao giờ từ fabric_batch.json. Report chỉ chép ID của set
và lô từ tên khóa, và hash 64 hex; không chép MSP, recorderId, lockedBy hay CID.

Giới hạn: cần refowner:<ref> do chaincode có B01 ghi. Set tạo qua supersede chưa có refowner nên bị báo lệch, cho
đến khi B03 xử lý. Công cụ tin bản export: ai sửa được cả state lẫn history thì qua được. Mới kiểm bằng fixture tổng
hợp; bước export từ mạng Fabric thật thuộc B06.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ballot-validation-ai", "src"))

import merkle  # noqa: E402

PUBLIC_KEYS = ("ballotcommit", "refowner", "expectedset", "batch", "batchofset", "model")
PRIVATE_KEYS = ("ballotpriv", "imgidx")          # không bao giờ được có trong public state
FIELDS = {"ballotcommit": {"commit": str},
          "batch": {"batchId": str, "setId": str, "root": str, "count": int, "status": str},
          "expectedset": {"setId": str, "refs": (list, type(None)), "status": str, "attestedEmpty": bool}}
# Mọi trường mà chaincode ghi. Trường khác là dấu hiệu dữ liệu riêng tư lọt ra public state.
ALLOWED = {"ballotcommit": {"commit", "recorder"},
           "batch": {"batchId", "setId", "root", "count", "recorder", "status", "createdAt"},
           "expectedset": {"setId", "refs", "status", "attestedEmpty", "recorder", "recorderId", "lockedBy",
                           "supersedes", "reason", "createdAt"},
           "model": {"modelSha256", "manifestSha256", "recorder"}}
HASH = re.compile(r"[0-9a-f]{64}")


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
    need(type(export.get("schema_version")) is int and export["schema_version"] == 1, "schema_version phải là số nguyên 1")
    state, history = export.get("state"), export.get("history")
    need(isinstance(state, dict) and isinstance(history, dict), "thiếu state hoặc history")
    need(type(export.get("key_count")) is int and export["key_count"] == len(state),
         "key_count khác số khóa trong state: export thiếu hoặc thừa dữ liệu")
    tables = {name: {} for name in PUBLIC_KEYS}
    found = []
    for key, value in state.items():
        prefix, colon, name = key.partition(":")
        if not colon or prefix not in tables:
            found.append({"kind": "unknown_key", "prefix": prefix if prefix in PRIVATE_KEYS else "other"})
            continue
        if prefix in ("refowner", "batchofset"):
            need(isinstance(value, str), f"giá trị {prefix} phải là chuỗi")
        for field, kind in FIELDS.get(prefix, {}).items():
            need(isinstance(value, dict) and field in value and isinstance(value[field], kind)
                 and not (kind is int and isinstance(value[field], bool)), f"{prefix} thiếu trường {field} hoặc sai kiểu")
        if prefix == "expectedset":
            need(all(isinstance(r, str) for r in value["refs"] or []), "refs phải là danh sách chuỗi")
        if prefix in ALLOWED and not (isinstance(value, dict) and set(value) <= ALLOWED[prefix]
                                      and all(isinstance(v, str) for k, v in value.items() if k not in FIELDS.get(prefix, {}))):
            found.append({"kind": "unexpected_field", "prefix": prefix})
        tables[prefix][name] = value
    return tables, history, found


def reconcile(tables, history, found):
    ballots, owners, sets, batches, batch_of_set = (
        tables[k] for k in ("ballotcommit", "refowner", "expectedset", "batch", "batchofset"))
    in_history = {key[len("batch:"):] for key in history if key.startswith("batch:")}
    known = {"set_id": sets.keys() | batch_of_set.keys(), "batch_id": batches.keys() | in_history}

    def shown(field, value):
        """Chỉ chép ID có thật trong tên khóa và hash. Giá trị khác có thể là CID bị chèn vào sổ."""
        if isinstance(value, str) and value and not (value in known[field] if field in known else HASH.fullmatch(value)):
            return "<invalid>"
        return value

    def bad(kind, set_ids=None, **where):
        found.append({"kind": kind, **{k: shown(k, v) for k, v in where.items()},
                      **({"set_ids": set_ids} if set_ids else {})})

    for commit, rec in ballots.items():
        if rec["commit"] != commit:
            bad("record_key", ref=commit)

    replaced = [rec.get("supersedes") for set_id, rec in sets.items() if rec.get("supersedes") != set_id]
    sets_of_ref = {}
    for set_id, rec in sets.items():
        if rec["setId"] != set_id:
            bad("record_key", set_id=set_id)
        if rec["status"] == "SUPERSEDED":
            if set_id not in replaced:
                bad("superseded_without_successor", set_id=set_id)
            continue
        if rec["status"] not in ("OPEN", "LOCKED"):
            bad("set_status", set_id=set_id)
        for ref in rec["refs"] or []:
            sets_of_ref.setdefault(ref, []).append(set_id)
            if owners.get(ref) != set_id:
                bad("refowner", set_id=set_id, ref=ref)
    for ref, in_sets in sets_of_ref.items():
        distinct = sorted(set(in_sets))
        if len(distinct) > 1:
            bad("ref_in_several_sets", ref=ref, set_ids=distinct)
        if len(distinct) < len(in_sets):
            bad("duplicate_ref", ref=ref, set_ids=distinct)
    refs_of_set = {set_id: set(rec["refs"] or []) for set_id, rec in sets.items()}
    for ref, set_id in owners.items():
        if ref not in refs_of_set.get(set_id, ()):
            bad("refowner", set_id=set_id, ref=ref)

    for set_id, batch_id in batch_of_set.items():
        if batch_id not in batches or batches[batch_id]["setId"] != set_id:
            bad("batchofset", set_id=set_id, batch_id=batch_id)

    for batch_id in in_history - batches.keys():                 # lô từng tồn tại nhưng không còn trong state
        bad("history", batch_id=batch_id)

    report = []
    for batch_id, rec in sorted(batches.items()):
        set_id, root = rec["setId"], None
        if rec["batchId"] != batch_id:
            bad("record_key", batch_id=batch_id)
        if batch_of_set.get(set_id) != batch_id:
            bad("batchofset", set_id=set_id, batch_id=batch_id)
        # Bản ghi lô chỉ được ghi đúng một lần. So bằng JSON vì trong Python 5 == 5.0 và 1 == True.
        if json.dumps(history.get("batch:" + batch_id), sort_keys=True) != json.dumps([rec], sort_keys=True):
            bad("history", batch_id=batch_id)
        if rec["status"] != "COMMITTED":
            bad("batch_status", batch_id=batch_id)
        if set_id not in sets:
            bad("missing_set", batch_id=batch_id, set_id=set_id)
        else:
            expected = sets[set_id]
            refs = expected["refs"] or []
            if expected["status"] != "LOCKED":
                bad("set_not_locked", batch_id=batch_id, set_id=set_id)
            if expected["attestedEmpty"] == bool(refs):
                bad("attested_empty_has_refs" if refs else "empty_not_attested", batch_id=batch_id, set_id=set_id)
            if rec["count"] != len(refs):
                bad("count", batch_id=batch_id, recorded=rec["count"], recomputed=len(refs))
            for ref in refs:
                if ref not in ballots:
                    bad("missing_ballotcommit", batch_id=batch_id, ref=ref)
            try:
                root = merkle.root(refs) if refs else ""
            except ValueError:
                bad("bad_ref", batch_id=batch_id, set_id=set_id)
            if rec["root"] != root:
                bad("root", batch_id=batch_id, recorded=rec["root"], recomputed=root)
        report.append({"batch_id": batch_id, "set_id": shown("set_id", set_id), "count": rec["count"],
                       "recorded_root": shown("root", rec["root"]), "recomputed_root": root})

    return {"report_version": 1, "result": "MISMATCH" if found else "CLEAN",
            "mismatches": sorted(found, key=lambda m: json.dumps(m, sort_keys=True)), "batches": report,
            # Không phải sai lệch, nhưng người đọc cần biết phần nào của sổ chưa nằm trong lô nào.
            "sets_without_batch": sorted(s for s, r in sets.items() if r["status"] != "SUPERSEDED" and s not in batch_of_set),
            "ballots_outside_sets": sum(c not in sets_of_ref for c in ballots)}


def main(argv):
    if len(argv) != 2:
        print("usage: reconcile_ledger.py <export.json> <report.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[0], "rb") as f:
            data = f.read()
        digest = hashlib.sha256(data).hexdigest()
        report = {**reconcile(*load(data)), "input_sha256": digest}
        out = (json.dumps(report, indent=1, sort_keys=True) + "\n").encode()
        with open(argv[1], "xb") as f:                           # "x": không ghi đè report cũ hay chính export
            f.write(out)
    except (BadExport, OSError) as e:
        print(f"NOT RECONCILED: {e}", file=sys.stderr)
        return 2
    print(f"{report['result']} mismatches={len(report['mismatches'])} "
          f"input_sha256={digest} output_sha256={hashlib.sha256(out).hexdigest()}")
    return 1 if report["mismatches"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
