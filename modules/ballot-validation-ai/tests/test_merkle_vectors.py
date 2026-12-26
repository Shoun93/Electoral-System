"""B05: vector Merkle dùng chung với Go (T-MRK-01, 02, 05, T-DUP-05b) và công cụ đối soát (T-REC-01 đến 07).

Chỉ dùng fixture tổng hợp; chưa đối soát bản export thật từ mạng Fabric (B06, NOT RUN).
Chạy: python -m unittest tests/test_merkle_vectors.py -v
"""
import contextlib
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

MODULE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.join(MODULE_DIR, "..", "..")
sys.path.insert(0, os.path.join(MODULE_DIR, "src"))

import merkle       # noqa: E402

TOOL = os.path.join(REPO, "modules", "blockchain-ledger", "tools", "reconcile_ledger.py")
with open(os.path.join(REPO, "testdata", "merkle_v2_vectors.json"), encoding="utf-8") as f:
    VECTORS = json.load(f)
ROOTS = {v["n"]: v["root"] for v in VECTORS["valid"]}


def leaves(n, start=0):
    return [hashlib.sha256(str(i).encode()).hexdigest() for i in range(start, start + n)]


class TestSharedVectors(unittest.TestCase):
    def test_t_mrk_01_t_mrk_05_valid_roots(self):
        self.assertEqual(sorted(ROOTS), [*range(1, 41), 127, 128, 129, 1000])
        for n, root in ROOTS.items():
            self.assertEqual(merkle.root(leaves(n)), root, n)

    def test_t_mrk_02_duplicate_leaves(self):
        case = VECTORS["duplicate_leaves"]
        self.assertEqual(merkle.root(case["leaves"]), case["root"])

    def test_t_mrk_01_t_mrk_02_malformed_rejected(self):
        self.assertEqual(len(VECTORS["rejected"]), 12)
        for case in VECTORS["rejected"]:
            for refs in ([case["leaf"]], [leaves(1)[0], case["leaf"]]):
                with self.subTest(case["name"], n=len(refs)), self.assertRaises(ValueError):
                    merkle.root(refs)
        with self.assertRaises(ValueError):
            merkle.root([])

    def test_t_dup_05b_other_case_rejected(self):
        c = leaves(1)[0]
        i = next(i for i, ch in enumerate(c) if ch.isalpha())
        for bad in (c.upper(), c[:i] + c[i].upper() + c[i + 1:]):
            with self.assertRaises(ValueError):
                merkle.root([bad])
        self.assertEqual(merkle.root([c]), ROOTS[1])


CID = "x509::CN=officer-secret::CN=ca"

# Mẫu do chaincode thật ghi với stub giả: A = 5 ref, hai lô; B = 3 ref, một lô 2; C đang đề xuất; D đã bị từ chối.
with open(os.path.join(REPO, "testdata", "ledger_export_b02.json"), encoding="utf-8") as f:
    SAMPLE = f.read()
A, B = "set_84127d9feb9345703f2ea1ce0c14f6df", "set_657f504b469e7f2a0d8ce3cd48119444"
C, D = "set_8bb50a315cad8ca1c897e7901947f597", "set_022000be2d14652d339be7d8b240daff"
A1, A2 = "batch_361c5c09fc74728ddc97d6282bdf9fc4", "batch_b228399a496b92f9366fe83684204859"
B1 = "batch_b4c42718221be9c112bc38fcf496820b"
BATCH_ROOTS = [(A1, A, 3, "0341b8b646dd55b27e2203019e1f1e7cd570e1fb10fc1adcbdc1b2ab83010537"),
               (A2, A, 2, "a18e33057cd1d42dc42c477d74bc04e1fb7b04dc51ecf726db42809f3451b3c2"),
               (B1, B, 2, "14afac2c4ef74017a6c9fab14e5e19dc752aef2fac3be16d94128defbeea1509")]
OTHER_SET, OTHER_BATCH = "set_" + "1" * 32, "batch_" + "2" * 32


def ledger_export():
    return json.loads(SAMPLE)


def old_export():
    """Định dạng trước B02: ID tự do, batchofset, trường cũ."""
    refs = leaves(5)
    state = {"batch:L1": {"batchId": "L1", "setId": "S1", "root": ROOTS[5], "count": 5, "recorder": "Org2MSP",
                          "status": "COMMITTED", "createdAt": "2026-01-01T00:00:00Z"},
             "batchofset:S1": "L1",
             "expectedset:S1": {"setId": "S1", "refs": refs, "status": "LOCKED", "attestedEmpty": False,
                                "recorder": "Org2MSP", "recorderId": CID, "lockedBy": CID + "-2",
                                "createdAt": "2026-01-01T00:00:00Z"}}
    for r in refs:
        state["ballotcommit:" + r] = {"commit": r, "recorder": "Org2MSP"}
        state["refowner:" + r] = "S1"
    return {"schema_version": 1, "key_count": len(state), "state": state,
            "history": {"batch:L1": [copy.deepcopy(state["batch:L1"])]}}


def aset(e, set_id):
    return e["state"]["expectedset:" + set_id]


def batch(e, batch_id):
    return e["state"]["batch:" + batch_id]


def edit_batch(e, batch_id, **changes):
    """Sửa cả state lẫn history, để chỉ còn đúng sai lệch cần thử."""
    batch(e, batch_id).update(changes)
    e["history"]["batch:" + batch_id] = [copy.deepcopy(batch(e, batch_id))]


def add_batch(e, batch_id, **fields):
    e["state"]["batch:" + batch_id] = dict(batch(e, A1), batchId=batch_id)
    edit_batch(e, batch_id, **fields)


class TestReconcile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.runs = 0

    def run_tool(self, export):
        """Trả về (exit code, byte của báo cáo hoặc None, stdout + stderr)."""
        self.runs += 1
        src, out = (os.path.join(self.dir, f"{name}-{self.runs}.json") for name in ("export", "report"))
        data = export if isinstance(export, bytes) else json.dumps(export).encode()
        with open(src, "wb") as f:
            f.write(data)
        p = subprocess.run([sys.executable, TOOL, src, out], capture_output=True, text=True, encoding="utf-8")
        with open(src, "rb") as f:
            self.assertEqual(f.read(), data)                     # đầu vào giữ nguyên
        if not os.path.exists(out):
            return p.returncode, None, p.stdout + p.stderr
        with open(out, "rb") as f:
            report = f.read()
        self.assertIn(hashlib.sha256(data).hexdigest(), p.stdout)
        self.assertIn(hashlib.sha256(report).hexdigest(), p.stdout)
        return p.returncode, report, p.stdout + p.stderr

    def assert_mismatch(self, export, kind, **fields):
        code, report, _ = self.run_tool(export)
        report = json.loads(report)
        self.assertEqual((code, report["result"]), (1, "MISMATCH"))
        wanted = {"kind": kind, **fields}
        self.assertTrue([m for m in report["mismatches"] if wanted.items() <= m.items()],
                        f"thiếu {wanted} trong {report['mismatches']}")
        return report

    def assert_refused(self, export):
        code, report, text = self.run_tool(export)
        self.assertEqual((code, report), (2, None))
        self.assertIn("NOT RECONCILED", text)                    # do công cụ từ chối, không phải do lỗi khởi động
        self.assertNotIn("Traceback", text)
        self.assertNotIn("CLEAN", text)

    def run_edited(self, edit):
        export = ledger_export()
        edit(export)
        export["key_count"] = len(export["state"])
        return export

    def check(self, cases):
        """cases: (tên, kind, trường định vị, sửa export)."""
        for name, kind, where, edit in cases:
            with self.subTest(name):
                self.assert_mismatch(self.run_edited(edit), kind, **where)

    def test_t_rec_01_clean_and_deterministic(self):
        export = ledger_export()
        code, report, _ = self.run_tool(export)
        self.assertEqual(code, 0)
        self.assertEqual(self.run_tool(export)[1], report)
        report = json.loads(report)
        self.assertEqual((report["report_version"], report["result"], report["mismatches"]), (2, "CLEAN", []))
        self.assertEqual([(b["batch_id"], b["set_id"], b["count"], b["recorded_root"], b["recomputed_root"])
                          for b in report["batches"]], [(b, s, n, r, r) for b, s, n, r in BATCH_ROOTS])
        self.assertEqual(report["sets"], [
            {"set_id": B, "status": "LOCKED", "count": 3, "refs_in_batches": 2},
            {"set_id": A, "status": "LOCKED", "count": 5, "refs_in_batches": 5},
            {"set_id": C, "status": "PROPOSED", "count": 2, "refs_in_batches": 0}])
        self.assertEqual((report["sets_without_batch"], report["ballots_outside_sets"]), ([C], 1))

    def test_t_rec_02_missing_ballot_record(self):
        export = ledger_export()
        ref = batch(export, A1)["refs"][1]
        del export["state"]["ballotcommit:" + ref]
        export["key_count"] -= 1
        report = self.assert_mismatch(export, "missing_ballotcommit", batch_id=A1, ref=ref)
        self.assertIn({"kind": "missing_ballotcommit", "set_id": A, "ref": ref}, report["mismatches"])

    def test_t_rec_03_tampered_root(self):
        self.check([("lô", "root", {"batch_id": A1}, lambda e: edit_batch(e, A1, root=ROOTS[4])),
                    ("set", "root", {"set_id": A}, lambda e: aset(e, A).update(root=ROOTS[4]))])

    def test_t_rec_04_reversed_refs(self):
        self.check([("lô", "root", {"batch_id": A1}, lambda e: edit_batch(e, A1, refs=batch(e, A1)["refs"][::-1])),
                    ("set", "root", {"set_id": A}, lambda e: aset(e, A)["refs"].reverse())])

    def test_t_rec_05_schema_version(self):
        for bad in (None, "1", 1.0, True, 2):
            export = ledger_export()
            export["schema_version"] = bad
            with self.subTest(repr(bad)):
                self.assert_refused(export)
        export = ledger_export()
        del export["schema_version"]
        self.assert_refused(export)

    def test_t_rec_06_no_client_identity_in_output(self):
        clean, broken = ledger_export(), ledger_export()
        aset(broken, A).update(recorderId=CID, lockedBy=CID)
        secret = [aset(clean, A)[k] for k in ("recorderHash", "approverHash")]
        for export, expected in ((clean, 0), (broken, 1)):
            code, report, text = self.run_tool(export)
            self.assertEqual(code, expected)
            for word in ("officer-secret", "x509", "recorder", "approver", "approvalTxId", "lockedBy", *secret):
                self.assertNotIn(word, report.decode() + text)

    def test_t_rec_07_stored_order_not_sorted_order(self):
        export = ledger_export()
        refs = batch(export, B1)["refs"][::-1]
        root = merkle.root(refs)
        self.assertNotEqual(root, merkle.root(sorted(refs)))
        aset(export, B)["refs"] = refs + aset(export, B)["refs"][2:]
        aset(export, B)["root"] = merkle.root(aset(export, B)["refs"])
        edit_batch(export, B1, refs=refs, root=root)
        report = self.assert_mismatch(export, "ref_order", set_id=B)
        self.assertIn({"kind": "ref_order", "batch_id": B1}, report["mismatches"])
        self.assertNotIn("root", [m["kind"] for m in report["mismatches"]])
        self.assertEqual(report["batches"][2]["recomputed_root"], root)

    def test_key_and_record_mismatches(self):
        ref = leaves(1, 9)[0]
        self.check([
            ("batchofset", "unknown_key", {"prefix": "other"}, lambda e: e["state"].update({"batchofset:" + A: A1})),
            ("imgidx", "unknown_key", {"prefix": "imgidx"}, lambda e: e["state"].update({"imgidx:x": "y"})),
            ("trường lạ ở set", "unexpected_field", {"prefix": "expectedset", "set_id": A},
             lambda e: aset(e, A).update(createdAt="x")),
            ("trường lạ ở lô", "unexpected_field", {"prefix": "batch", "batch_id": A1},
             lambda e: edit_batch(e, A1, status="COMMITTED")),
            ("trường lạ ở phiếu", "unexpected_field", {"prefix": "ballotcommit"},
             lambda e: next(iter(v for k, v in e["state"].items() if k.startswith("ballotcommit:")))
             .update(pred={"pred": "blank"})),
            ("trường lạ ở model", "unexpected_field", {"prefix": "model"},
             lambda e: next(v for k, v in e["state"].items() if k.startswith("model:")).update(x="y")),
            ("ID set sai dạng", "id_format", {"set_id": "<invalid>"},
             lambda e: e["state"].update({"expectedset:S1": dict(aset(e, D), setId="S1")})),
            ("ID lô sai dạng", "id_format", {"batch_id": "<invalid>"}, lambda e: add_batch(e, A1 + "\n")),
            ("set khác khóa", "record_key", {"set_id": A}, lambda e: aset(e, A).update(setId=B)),
            ("lô khác khóa", "record_key", {"batch_id": A1}, lambda e: edit_batch(e, A1, batchId=A2)),
            ("phiếu khác khóa", "record_key", {},
             lambda e: e["state"].update({"ballotcommit:" + ref: {"commit": A, "recorder": "Org2MSP"}})),
        ])

    def test_set_mismatches(self):
        cases = [(status, "set_status", {"set_id": C}, lambda e, s=status: aset(e, C).update(status=s))
                 for status in ("CLOSED", "SUPERSEDED", "OPEN", "")]
        cases += [
            ("set rỗng", "empty_set", {"set_id": C}, lambda e: aset(e, C).update(refs=[], count=0)),
            ("đảo thứ tự", "ref_order", {"set_id": C}, lambda e: aset(e, C)["refs"].reverse()),
            ("ref lặp", "ref_order", {"set_id": C}, lambda e: aset(e, C)["refs"].append(aset(e, C)["refs"][-1])),
            ("ref lặp, kind riêng", "duplicate_ref", {"set_id": C},
             lambda e: aset(e, C)["refs"].append(aset(e, C)["refs"][-1])),
            ("count", "count", {"set_id": D, "recorded": 3, "recomputed": 2}, lambda e: aset(e, D).update(count=3)),
            ("root của set đã từ chối", "root", {"set_id": D}, lambda e: aset(e, D).update(root=ROOTS[1])),
            ("ref chữ hoa", "bad_ref", {"set_id": C},
             lambda e: aset(e, C)["refs"].__setitem__(0, aset(e, C)["refs"][0].upper())),
            ("set LOCKED thiếu phiếu", "missing_ballotcommit", {"set_id": B},
             lambda e: e["state"].pop("ballotcommit:" + aset(e, B)["refs"][2])),
            ("supersedes", "reserved_field", {"set_id": A}, lambda e: aset(e, A).update(supersedes=A)),
            ("reasonCode", "reserved_field", {"set_id": A}, lambda e: aset(e, A).update(reasonCode="x")),
        ]
        for name, set_id, changes in (
                ("recorderHash sai", C, {"recorderHash": CID}),
                ("recorderHash chữ hoa", A, {"recorderHash": "A" * 64}),
                ("thiếu người duyệt", A, {"approverHash": ""}),
                ("người duyệt sai dạng", A, {"approverHash": CID}),
                ("người duyệt trùng người ghi", A, {"approverHash": "a" * 64, "recorderHash": "a" * 64}),
                ("thiếu giao dịch duyệt", A, {"approvalTxId": ""}),
                ("PROPOSED có người duyệt", C, {"approverHash": "a" * 64}),
                ("REJECTED có giao dịch duyệt", D, {"approvalTxId": "tx1"})):
            cases.append((name, "approval", {"set_id": set_id},
                          lambda e, s=set_id, c=changes: aset(e, s).update(c)))
        self.check(cases)

    def test_refowner_each_direction(self):
        ref, free = json.loads(SAMPLE)["state"]["expectedset:" + D]["refs"]        # ref: thuộc C; free: tự do
        self.check([
            ("ref của set không có chủ", "refowner", {"set_id": C, "ref": ref},
             lambda e: e["state"].pop("refowner:" + ref)),
            ("chủ là set không chứa ref", "refowner", {"set_id": A, "ref": free},
             lambda e: e["state"].update({"refowner:" + free: A})),
            ("chủ là set đã từ chối", "refowner", {"set_id": D, "ref": free},
             lambda e: e["state"].update({"refowner:" + free: D})),
            ("chủ là set không tồn tại", "refowner", {"set_id": OTHER_SET, "ref": free},
             lambda e: e["state"].update({"refowner:" + free: OTHER_SET})),
            ("hai set đang hoạt động", "ref_in_several_sets", {"set_ids": [B, C], "ref": ref},
             lambda e: aset(e, B)["refs"].append(ref)),
        ])

    def test_batch_mismatches(self):
        foreign = json.loads(SAMPLE)["state"]["expectedset:" + B]["refs"][2]
        self.check([
            ("không có set", "missing_set", {"batch_id": A1, "set_id": OTHER_SET},
             lambda e: edit_batch(e, A1, setId=OTHER_SET)),
            ("set chưa khóa", "set_not_locked", {"batch_id": B1},
             lambda e: aset(e, B).update(status="PROPOSED", approverHash="", approvalTxId="")),
            ("lô rỗng", "empty_batch", {"batch_id": A1}, lambda e: edit_batch(e, A1, refs=[], count=0)),
            ("đảo thứ tự", "ref_order", {"batch_id": A1},
             lambda e: edit_batch(e, A1, refs=batch(e, A1)["refs"][::-1])),
            ("ref lặp", "duplicate_ref", {"batch_id": B1},
             lambda e: edit_batch(e, B1, refs=batch(e, B1)["refs"][:1] * 2)),
            ("count", "count", {"batch_id": A1, "recorded": 4, "recomputed": 3}, lambda e: edit_batch(e, A1, count=4)),
            ("ref sai", "bad_ref", {"batch_id": A1}, lambda e: edit_batch(e, A1, refs=[CID])),
            ("ref ngoài set", "ref_not_in_set", {"batch_id": A1, "ref": foreign},
             lambda e: edit_batch(e, A1, refs=[foreign])),
            ("không liền nhau", "not_contiguous", {"batch_id": A1},
             lambda e: edit_batch(e, A1, refs=batch(e, A1)["refs"][::2])),
            ("thiếu phiếu", "missing_ballotcommit", {"batch_id": A2},
             lambda e: e["state"].pop("ballotcommit:" + batch(e, A2)["refs"][0])),
            ("recorderHash", "approval", {"batch_id": A1}, lambda e: edit_batch(e, A1, recorderHash=CID)),
        ])
        report = json.loads(self.run_tool(self.run_edited(lambda e: edit_batch(e, A1, refs=[foreign])))[1])
        self.assertNotIn("not_contiguous", [m["kind"] for m in report["mismatches"]])

    def test_refbatch_each_direction(self):
        ref = json.loads(SAMPLE)["state"]["batch:" + A1]["refs"][0]
        free = json.loads(SAMPLE)["state"]["expectedset:" + B]["refs"][2]           # chưa vào lô nào
        self.check([
            ("ref của lô không có chỉ mục", "refbatch", {"batch_id": A1, "ref": ref},
             lambda e: e["state"].pop("refbatch:" + ref)),
            ("chỉ mục tới lô không chứa ref", "refbatch", {"batch_id": B1, "ref": free},
             lambda e: e["state"].update({"refbatch:" + free: B1})),
            ("chỉ mục tới lô không tồn tại", "refbatch", {"batch_id": OTHER_BATCH, "ref": free},
             lambda e: e["state"].update({"refbatch:" + free: OTHER_BATCH})),
            ("T-Q321-02: chỉ mục tới lô khác của set", "refbatch", {"batch_id": A2, "ref": ref},
             lambda e: e["state"].update({"refbatch:" + ref: A2})),
            ("T-Q321-03: chỉ mục tới lô của set khác", "refbatch", {"batch_id": B1, "ref": ref},
             lambda e: e["state"].update({"refbatch:" + ref: B1})),
        ])
        # Lô thừa: refbatch của ref vẫn trỏ tới lô đúng (giới hạn của VerifySet).
        export = self.run_edited(lambda e: add_batch(e, OTHER_BATCH, refs=[ref], count=1, root=merkle.root([ref])))
        report = self.assert_mismatch(export, "refbatch", batch_id=OTHER_BATCH, ref=ref)
        self.assertIn({"kind": "ref_in_several_batches", "ref": ref, "batch_ids": [OTHER_BATCH, A1]},
                      report["mismatches"])

    def test_batch_history(self):
        def emptied(e):
            e["state"].clear()

        for name, edit in {
            "lô bị xóa khỏi state": lambda e: e["state"].pop("batch:" + A1), "state rỗng": emptied,
            "thiếu lịch sử": lambda e: e["history"].pop("batch:" + A1),
            "ghi hai lần": lambda e: e["history"]["batch:" + A1].append(batch(e, A1)),
            "state khác lịch sử": lambda e: batch(e, A1).update(recorderHash="a" * 64),
            "cùng giá trị, khác kiểu số": lambda e: e["history"]["batch:" + A1][0].update(count=3.0),
        }.items():
            with self.subTest(name):
                self.assert_mismatch(self.run_edited(edit), "history", batch_id=A1)

    def test_partly_covered_set_is_clean_and_visible(self):
        def uncovered(e):
            for ref in batch(e, B1)["refs"]:
                del e["state"]["refbatch:" + ref]
            del e["state"]["batch:" + B1], e["history"]["batch:" + B1]

        code, report, _ = self.run_tool(self.run_edited(uncovered))
        report = json.loads(report)
        self.assertEqual((code, report["mismatches"]), (0, []))
        self.assertEqual((report["sets"][0]["refs_in_batches"], report["sets_without_batch"]), (0, [B, C]))

    def test_old_format_is_never_clean(self):
        code, _, text = self.run_tool(old_export())
        self.assertNotEqual(code, 0)
        self.assertNotIn("CLEAN", text)

    def test_values_from_a_tampered_ledger_are_not_echoed(self):
        ref = json.loads(SAMPLE)["state"]["batch:" + A1]["refs"][0]
        for name, edit in {
            "root": lambda e: edit_batch(e, A1, root=CID),
            "root của set": lambda e: aset(e, A).update(root=CID),
            "setId": lambda e: edit_batch(e, A1, setId=CID),
            "batchId": lambda e: edit_batch(e, A1, batchId=CID),
            "status": lambda e: aset(e, A).update(status=CID),
            "approval": lambda e: aset(e, A).update(recorderHash=CID, approverHash=CID, approvalTxId=CID),
            "refowner": lambda e: e["state"].update({"refowner:" + ref: CID}),
            "refbatch": lambda e: e["state"].update({"refbatch:" + ref: CID}),
            "khóa refowner": lambda e: e["state"].update({"refowner:" + CID: A}),
            "khóa set": lambda e: e["state"].update({"expectedset:" + CID: dict(aset(e, A), setId=CID)}),
            "khóa lô": lambda e: add_batch(e, CID),
            "lịch sử": lambda e: e["history"].update({"batch:" + CID: []}),
            "refs": lambda e: aset(e, A)["refs"].__setitem__(0, CID),
            "refs của lô": lambda e: edit_batch(e, A1, refs=[CID, CID]),
            "commit": lambda e: e["state"]["ballotcommit:" + ref].update(commit=CID),
            "khóa lạ": lambda e: e["state"].update({CID: 1}),
            "tên trường lạ": lambda e: edit_batch(e, A1, **{CID: 1}),
        }.items():
            with self.subTest(name):
                code, report, text = self.run_tool(self.run_edited(edit))
                self.assertEqual(code, 1)
                for word in ("officer-secret", "x509"):
                    self.assertNotIn(word, report.decode() + text)
        report = json.loads(self.run_tool(self.run_edited(lambda e: aset(e, A).update(status=CID, root=CID)))[1])
        self.assertEqual(report["sets"][1]["status"], "<invalid>")
        self.assertIn("<invalid>", [m.get("recorded") for m in report["mismatches"]])

    def test_unknown_key_reported_without_its_value(self):
        export = ledger_export()
        export["state"]["imgidx:" + "cd" * 32] = "ab" * 16         # không bao giờ được có trong public state
        export["key_count"] += 1
        report = self.assert_mismatch(export, "unknown_key", prefix="imgidx")
        self.assertNotIn("cd" * 32, json.dumps(report))

    def test_missing_or_wrongly_typed_record_field_refused(self):
        state = json.loads(SAMPLE)["state"]
        for key in ("expectedset:" + A, "batch:" + A1,
                    *(next(k for k in state if k.startswith(p)) for p in ("ballotcommit:", "model:"))):
            for field, value in state[key].items():
                wrong = [None, {}] + ([True, float(value)] if type(value) is int else [1])
                wrong += [[1]] if field == "refs" else []
                for bad in ["<thiếu>", *wrong]:
                    export = ledger_export()
                    if bad == "<thiếu>":
                        del export["state"][key][field]
                    else:
                        export["state"][key][field] = bad
                    with self.subTest(key.split(":")[0], field=field, bad=bad):
                        self.assert_refused(export)
        for key in (next(k for k in state if k.startswith(p)) for p in ("refowner:", "refbatch:")):
            export = ledger_export()
            export["state"][key] = [state[key]]
            with self.subTest(key.split(":")[0]):
                self.assert_refused(export)
        export = ledger_export()
        export["state"]["batch:" + A1] = []
        self.assert_refused(export)

    def test_malformed_or_truncated_export_refused(self):
        whole = json.dumps(ledger_export())
        short = ledger_export()
        del short["state"]["batch:" + A1]
        no_history = ledger_export()
        del no_history["history"]
        not_finite = ledger_export()
        batch(not_finite, A1)["x"] = float("nan")
        key = f'"batch:{A1}":'
        duplicate = whole.replace(key, key + " {}, " + key, 1)
        for name, export in {"cắt giữa chừng": whole[:-40].encode(), "thiếu khóa so với key_count": short,
                             "thiếu history": no_history, "NaN": not_finite, "khóa JSON lặp": duplicate.encode(),
                             "không phải object": b"[]", "không phải UTF-8": b"\xff\xfe"}.items():
            with self.subTest(name):
                self.assert_refused(export)

    def test_batch_of_rejected_set_and_later_ref_without_refbatch(self):
        ref = json.loads(SAMPLE)["state"]["batch:" + A1]["refs"][1]
        self.check([
            ("lô của set đã từ chối", "set_not_locked", {"batch_id": B1},
             lambda e: aset(e, B).update(status="REJECTED", approverHash="", approvalTxId="")),
            ("thiếu refbatch của ref sau", "refbatch", {"batch_id": A1, "ref": ref},
             lambda e: e["state"].pop("refbatch:" + ref)),
        ])

    def test_unrecorded_ref_of_unlocked_set_is_clean(self):
        for set_id in (C, D):
            export = self.run_edited(lambda e: e["state"].pop("ballotcommit:" + aset(e, set_id)["refs"][-1]))
            code, report, _ = self.run_tool(export)
            with self.subTest(set_id):
                self.assertEqual((code, json.loads(report)["mismatches"]), (0, []))

    def test_wrong_owner_is_reported_for_both_sets(self):
        ref = json.loads(SAMPLE)["state"]["expectedset:" + A]["refs"][0]
        report = self.assert_mismatch(self.run_edited(lambda e: e["state"].update({"refowner:" + ref: B})),
                                      "refowner", set_id=A, ref=ref)
        self.assertIn({"kind": "refowner", "set_id": B, "ref": ref}, report["mismatches"])

    def test_same_bytes_under_two_hash_seeds(self):
        def no_owners(e):
            for ref in aset(e, A)["refs"]:
                del e["state"]["refowner:" + ref]

        export = self.run_edited(no_owners)
        reports = []
        for seed in ("1", "2"):
            with unittest.mock.patch.dict(os.environ, PYTHONHASHSEED=seed):
                reports.append(self.run_tool(export)[1])
        self.assertEqual(reports[0], reports[1])
        self.assertEqual(len(json.loads(reports[0])["mismatches"]), 5)

    def test_characters_after_or_uppercase_in_ids_and_hashes(self):
        good = json.loads(SAMPLE)["state"]["expectedset:" + A]
        upper = "set_" + A[4:].upper()

        def add_set(e, set_id):
            e["state"]["expectedset:" + set_id] = dict(aset(e, D), setId=set_id)

        cases = [(name, "id_format", {"set_id": "<invalid>"}, lambda e, s=s: add_set(e, s))
                 for name, s in (("đuôi sau ID set", D + "0"), ("ID set chữ hoa", upper))]
        cases.append(("đuôi sau ID lô", "id_format", {"batch_id": "<invalid>"}, lambda e: add_batch(e, A1 + "0")))
        cases += [(field + " có đuôi", "approval", {"set_id": A},
                   lambda e, f=field: aset(e, A).update({f: good[f] + "0"}))
                  for field in ("recorderHash", "approverHash")]
        cases.append(("recorderHash của lô có đuôi", "approval", {"batch_id": A1},
                      lambda e: edit_batch(e, A1, recorderHash=good["recorderHash"] + "0")))
        self.check(cases)

    def test_ballot_and_model_records(self):
        state = json.loads(SAMPLE)["state"]
        ballot = next(k for k in state if k.startswith("ballotcommit:"))
        model = next(k for k in state if k.startswith("model:"))

        def rekey(e, key, new, field):
            e["state"][new] = dict(e["state"].pop(key), **{field: new.partition(":")[2]})

        self.check([
            ("khóa phiếu không phải hex", "id_format", {"ref": "<invalid>"},
             lambda e: rekey(e, ballot, ballot + "0", "commit")),
            ("MSP của phiếu", "recorder", {"ref": ballot.partition(":")[2]},
             lambda e: e["state"][ballot].update(recorder="Org1MSP")),
            ("khóa model không phải hex", "id_format", {"prefix": "model"},
             lambda e: rekey(e, model, model + "0", "modelSha256")),
            ("khóa model khác modelSha256", "record_key", {"prefix": "model"},
             lambda e: e["state"][model].update(modelSha256="a" * 64)),
            ("manifestSha256", "bad_hash", {"prefix": "model"},
             lambda e: e["state"][model].update(manifestSha256="A" * 64)),
            ("MSP của model", "recorder", {"prefix": "model"},
             lambda e: e["state"][model].update(recorder="Org2MSP")),
        ])

    def test_unknown_envelope_field_or_history_key_refused(self):
        for name, edit in {"trường lạ ở ngoài": lambda e: e.update({CID: 1}),
                           "khóa history lạ": lambda e: e["history"].update({CID: []})}.items():
            export = ledger_export()
            edit(export)
            with self.subTest(name):
                self.assert_refused(export)
                self.assertNotIn("officer-secret", self.run_tool(export)[2])

    def test_count_out_of_range_is_not_echoed(self):
        for count, expected in ((0, 0), (9999, 9999), (10000, "<invalid>"), (-1, "<invalid>")):
            def edit(e):
                aset(e, A).update(count=count)
                edit_batch(e, A1, count=count)

            report = json.loads(self.run_tool(self.run_edited(edit))[1])
            with self.subTest(count):
                self.assertEqual((report["sets"][1]["count"], report["batches"][0]["count"]), (expected, expected))
                self.assertEqual([m["recorded"] for m in report["mismatches"] if m["kind"] == "count"],
                                 [expected, expected])

    @unittest.skipUnless(os.name == "posix", "cần RLIMIT_FSIZE để làm hỏng lần ghi")
    def test_partial_report_is_removed(self):
        import resource

        src, out = os.path.join(self.dir, "e.json"), os.path.join(self.dir, "r.json")
        with open(src, "w", encoding="utf-8") as f:
            f.write(SAMPLE)
        p = subprocess.run([sys.executable, "-B", TOOL, src, out], capture_output=True,
                           preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (10, 10)))
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"NOT RECONCILED", p.stderr)
        self.assertFalse(os.path.exists(out))

    def test_h09_bad_ref_is_not_also_a_root_mismatch(self):
        def edit(e):
            aset(e, A)["refs"][0] = "x"
            edit_batch(e, A1, refs=["x", *batch(e, A1)["refs"][1:]])

        report = json.loads(self.run_tool(self.run_edited(edit))[1])
        for where in ({"set_id": A}, {"batch_id": A1}):
            kinds = {m["kind"] for m in report["mismatches"] if where.items() <= m.items()}
            self.assertIn("bad_ref", kinds)
            self.assertNotIn("root", kinds)
        self.assertIsNone(report["batches"][0]["recomputed_root"])

    def test_h09_max_bytes(self):
        data = json.dumps(ledger_export()).encode()
        src, out = os.path.join(self.dir, "e.json"), os.path.join(self.dir, "r.json")
        with open(src, "wb") as f:
            f.write(data)

        def run(*args):
            return subprocess.run([sys.executable, TOOL, *args], capture_output=True, timeout=60)

        for bad in (["--max-bytes", str(len(data) - 1)], ["--max-bytes", "0"], ["--max-bytes", "-1"],
                    ["--max-bytes", "x"], ["--max-bytes"]):
            with self.subTest(bad):
                self.assertEqual(run(src, out, *bad).returncode, 2)
                self.assertFalse(os.path.exists(out))
        self.assertIn(b"NOT RECONCILED", run(src, out, "--max-bytes", str(len(data) - 1)).stderr)
        for i, args in enumerate((["--max-bytes", str(len(data))], ["--max-bytes", "9" * 18])):
            self.assertEqual(run(*args, src, out + str(i)).returncode, 0)

    def test_h09_default_limit_is_100_mib(self):
        src, out = os.path.join(self.dir, "e.json"), os.path.join(self.dir, "r.json")
        with open(src, "wb") as f:
            f.truncate(100 * 1024 * 1024 + 1)
        p = subprocess.run([sys.executable, TOOL, src, out], capture_output=True, timeout=60)
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"--max-bytes", p.stderr)
        self.assertFalse(os.path.exists(out))

    @unittest.skipUnless(os.path.exists("/dev/stdin"), "cần /dev/stdin")
    def test_h09_too_large_export_is_not_read_completely(self):
        out = os.path.join(self.dir, "r.json")
        p = subprocess.Popen([sys.executable, TOOL, "/dev/stdin", out, "--max-bytes", "10"],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.addCleanup(p.stderr.close)
        self.addCleanup(p.stdin.close)
        self.addCleanup(p.kill)
        with contextlib.suppress(BrokenPipeError):
            p.stdin.write(b"x" * 11)
            p.stdin.flush()
        # stdin còn mở: công cụ đọc hết file thì sẽ chờ mãi.
        self.assertEqual(p.wait(timeout=30), 2)
        self.assertIn(b"--max-bytes", p.stderr.read())
        self.assertFalse(os.path.exists(out))

    def test_existing_report_is_not_overwritten(self):
        src, out = os.path.join(self.dir, "e.json"), os.path.join(self.dir, "r.json")
        for path, text in ((src, json.dumps(ledger_export())), (out, "cũ")):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        for target in (out, src):                                # kể cả khi trỏ nhầm vào chính đầu vào
            with open(target, encoding="utf-8") as f:
                before = f.read()
            p = subprocess.run([sys.executable, TOOL, src, target], capture_output=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn(b"NOT RECONCILED", p.stderr)
            with open(target, encoding="utf-8") as f:
                self.assertEqual(f.read(), before)


if __name__ == "__main__":
    unittest.main()
