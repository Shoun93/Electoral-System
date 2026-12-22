"""B05: vector Merkle dùng chung với Go (T-MRK-01, 02, 05, T-DUP-05b) và công cụ đối soát (T-REC-01 đến 07).

Chỉ dùng fixture tổng hợp; chưa đối soát bản export thật từ mạng Fabric (B06, NOT RUN).
Chạy: python -m unittest tests/test_merkle_vectors.py -v
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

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
        self.assertEqual(len(VECTORS["rejected"]), 10)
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


def ledger_export():
    """Hai lô sạch: L1 gồm 5 ref theo thứ tự đăng ký (chưa sắp xếp), L2 là lô rỗng đã xác nhận."""
    refs = leaves(5)
    state = {"batch:L1": {"batchId": "L1", "setId": "S1", "root": ROOTS[5], "count": 5, "recorder": "Org2MSP",
                          "status": "COMMITTED", "createdAt": "2026-01-01T00:00:00Z"},
             "batchofset:S1": "L1",
             "expectedset:S1": {"setId": "S1", "refs": refs, "status": "LOCKED", "attestedEmpty": False,
                                "recorder": "Org2MSP", "recorderId": CID, "lockedBy": CID + "-2",
                                "createdAt": "2026-01-01T00:00:00Z"},
             "batch:L2": {"batchId": "L2", "setId": "S2", "root": "", "count": 0, "recorder": "Org2MSP",
                          "status": "COMMITTED", "createdAt": "2026-01-01T00:00:00Z"},
             "batchofset:S2": "L2",
             "expectedset:S2": {"setId": "S2", "refs": None, "status": "LOCKED", "attestedEmpty": True,
                                "recorder": "Org3MSP", "recorderId": CID, "lockedBy": CID,
                                "createdAt": "2026-01-01T00:00:00Z"}}
    for r in refs:
        state["ballotcommit:" + r] = {"commit": r, "recorder": "Org2MSP"}
        state["refowner:" + r] = "S1"
    return {"schema_version": 1, "key_count": len(state), "state": state,
            "history": {k: [copy.deepcopy(state[k])] for k in ("batch:L1", "batch:L2")}}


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

    def test_t_rec_01_clean_and_deterministic(self):
        export = ledger_export()
        code, report, _ = self.run_tool(export)
        self.assertEqual(code, 0)
        self.assertEqual(self.run_tool(export)[1], report)
        report = json.loads(report)
        self.assertEqual((report["result"], report["mismatches"]), ("CLEAN", []))
        self.assertEqual([(b["batch_id"], b["recomputed_root"]) for b in report["batches"]],
                         [("L1", ROOTS[5]), ("L2", "")])

    def test_t_rec_02_missing_ballot_record(self):
        export, ref = ledger_export(), leaves(5)[2]
        del export["state"]["ballotcommit:" + ref]
        export["key_count"] -= 1
        self.assert_mismatch(export, "missing_ballotcommit", batch_id="L1", ref=ref)

    def test_t_rec_03_tampered_root(self):
        export = ledger_export()
        export["state"]["batch:L1"]["root"] = export["history"]["batch:L1"][0]["root"] = ROOTS[4]
        self.assert_mismatch(export, "root", batch_id="L1")

    def test_t_rec_04_reversed_refs(self):
        export = ledger_export()
        export["state"]["expectedset:S1"]["refs"].reverse()
        self.assert_mismatch(export, "root", batch_id="L1")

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
        broken["state"]["batch:L1"]["root"] = ROOTS[4]
        for export in (clean, broken):
            _, report, text = self.run_tool(export)
            for word in ("officer-secret", "x509", "recorderId", "lockedBy", "recorder"):
                self.assertNotIn(word, report.decode() + text)

    def test_t_rec_07_stored_order_not_sorted_order(self):
        refs = leaves(5)
        self.assertNotEqual(refs, sorted(refs))
        self.assertEqual(self.run_tool(ledger_export())[0], 0)
        export = ledger_export()
        export["state"]["expectedset:S1"]["refs"] = sorted(refs)
        self.assert_mismatch(export, "root", batch_id="L1")

    def test_overlapping_batches(self):
        export, ref = ledger_export(), leaves(1)[0]
        s = export["state"]
        s["expectedset:S3"] = dict(s["expectedset:S1"], setId="S3", refs=[ref])
        s["batch:L3"] = dict(s["batch:L1"], batchId="L3", setId="S3", root=ROOTS[1], count=1)
        s["batchofset:S3"] = "L3"
        export["key_count"] += 3
        self.assert_mismatch(export, "ref_in_several_sets", ref=ref, set_ids=["S1", "S3"])

    def test_other_mismatches(self):
        ref = leaves(1)[0]
        for kind, edit in {
            "count": lambda s: s["batch:L1"].update(count=4),
            "missing_set": lambda s: s["batch:L1"].update(setId="S9"),
            "set_not_locked": lambda s: s["expectedset:S1"].update(status="OPEN"),
            "empty_not_attested": lambda s: s["expectedset:S2"].update(attestedEmpty=False),
            "batchofset": lambda s: s.update({"batchofset:S1": "L2"}),
            "refowner": lambda s: s.update({"refowner:" + ref: "S2"}),
            "record_key": lambda s: s["ballotcommit:" + ref].update(commit=leaves(1, 9)[0]),
            "bad_ref": lambda s: s["expectedset:S1"]["refs"].__setitem__(0, ref.upper()),
            "batch_status": lambda s: s["batch:L1"].update(status="REWRITTEN"),
            "attested_empty_has_refs": lambda s: s["expectedset:S1"].update(attestedEmpty=True),
            "root": lambda s: s["batch:L2"].update(root=ROOTS[1]),
            "duplicate_ref": lambda s: s["expectedset:S1"]["refs"].append(ref),
            "set_status": lambda s: s["expectedset:S1"].update(status="GARBAGE"),
            "superseded_without_successor": lambda s: s["expectedset:S1"].update(status="SUPERSEDED"),
            "unexpected_field": lambda s: s["ballotcommit:" + ref].update(pred="valid"),
        }.items():
            export = ledger_export()
            edit(export["state"])
            with self.subTest(kind):
                self.assert_mismatch(export, kind)

    def test_set_cannot_supersede_itself_and_fields_hold_no_objects(self):
        export, ref = ledger_export(), leaves(1)[0]
        s = export["state"]
        s["expectedset:S3"] = dict(s["expectedset:S2"], setId="S3", status="SUPERSEDED", supersedes="S3")
        export["key_count"] += 1
        self.assert_mismatch(export, "superseded_without_successor", set_id="S3")
        export = ledger_export()
        export["state"]["ballotcommit:" + ref]["recorder"] = {"pred": "blank"}
        self.assert_mismatch(export, "unexpected_field")

    def test_each_one_sided_link_is_reported(self):
        ref, other = leaves(1)[0], leaves(1, 9)[0]
        for name, wanted, edit in (
                ("set có tên khác khóa", {"kind": "record_key", "set_id": "S1"},
                 lambda s: s["expectedset:S1"].update(setId="S2")),
                ("lô có tên khác khóa", {"kind": "record_key", "batch_id": "L1"},
                 lambda s: s["batch:L1"].update(batchId="L2")),
                ("ref của set không có chủ", {"kind": "refowner", "ref": ref, "set_id": "S1"},
                 lambda s: s.pop("refowner:" + ref)),
                ("chủ trỏ tới set không chứa ref", {"kind": "refowner", "ref": other, "set_id": "S1"},
                 lambda s: s.update({"refowner:" + other: "S1"})),
                ("lô không có batchofset", {"kind": "batchofset", "batch_id": "L1", "set_id": "S1"},
                 lambda s: s.pop("batchofset:S1")),
                ("batchofset trỏ tới lô của set khác", {"kind": "batchofset", "batch_id": "L1", "set_id": "S9"},
                 lambda s: s.update({"batchofset:S9": "L1"}))):
            export = ledger_export()
            edit(export["state"])
            export["key_count"] = len(export["state"])
            with self.subTest(name):
                self.assert_mismatch(export, **wanted)

    def test_batch_history(self):
        def deleted(e):
            for key in ("batch:L1", "batchofset:S1"):
                del e["state"][key]

        def emptied(e):
            e["state"].clear()

        for name, edit in {
            "lô bị xóa khỏi state": deleted, "state rỗng": emptied,
            "thiếu lịch sử": lambda e: e["history"].pop("batch:L1"),
            "ghi hai lần": lambda e: e["history"]["batch:L1"].append(e["history"]["batch:L1"][0]),
            "state khác lịch sử": lambda e: e["state"]["batch:L1"].update(createdAt="2026-01-02T00:00:00Z"),
            "cùng giá trị, khác kiểu số": lambda e: e["history"]["batch:L1"][0].update(count=5.0),
        }.items():
            export = ledger_export()
            edit(export)
            export["key_count"] = len(export["state"])
            with self.subTest(name):
                self.assert_mismatch(export, "history", batch_id="L1")

    def test_sets_without_batch_are_clean_and_listed(self):
        export, refs = ledger_export(), leaves(2, 20)
        s = export["state"]
        for set_id, status, ref in (("S3", "OPEN", refs[0]), ("S4", "LOCKED", refs[1])):
            s["expectedset:" + set_id] = dict(s["expectedset:S1"], setId=set_id, status=status, refs=[ref])
            s["refowner:" + ref] = set_id
        s["ballotcommit:" + leaves(1, 30)[0]] = {"commit": leaves(1, 30)[0], "recorder": "Org2MSP"}
        s["model:" + leaves(1, 31)[0]] = {"modelSha256": leaves(1, 31)[0], "manifestSha256": leaves(1, 32)[0],
                                         "recorder": "Org1MSP"}
        export["key_count"] = len(s)
        code, report, _ = self.run_tool(export)
        report = json.loads(report)
        self.assertEqual((code, report["mismatches"]), (0, []))
        self.assertEqual((report["sets_without_batch"], report["ballots_outside_sets"]), (["S3", "S4"], 1))

    def test_superseding_set_does_not_own_its_refs_yet(self):
        # ProposeSupersedeExpectedSet chưa ghi refowner cho set mới (B-026, để B03): báo lệch là chủ ý.
        export, ref = ledger_export(), leaves(1, 20)[0]
        s = export["state"]
        s["expectedset:S3"] = dict(s["expectedset:S1"], setId="S3", status="SUPERSEDED", refs=[ref])
        s["expectedset:S4"] = dict(s["expectedset:S1"], setId="S4", refs=[ref], supersedes="S3", reason="sai danh sách")
        s["refowner:" + ref] = "S3"
        export["key_count"] = len(s)
        report = self.assert_mismatch(export, "refowner", set_id="S4", ref=ref)
        self.assertEqual(len(report["mismatches"]), 1)

    def test_values_from_a_tampered_ledger_are_not_echoed(self):
        ref = leaves(1)[0]
        for name, edit in {
            "root": lambda s: s["batch:L1"].update(root=CID),
            "setId": lambda s: s["batch:L1"].update(setId=CID),
            "refowner": lambda s: s.update({"refowner:" + ref: CID}),
            "batchofset": lambda s: s.update({"batchofset:S1": CID}),
            "refs": lambda s: s["expectedset:S1"]["refs"].__setitem__(0, CID),
            "ref lặp": lambda s: s["expectedset:S1"].update(refs=[CID, CID]),
            "commit": lambda s: s["ballotcommit:" + ref].update(commit=CID),
            "khóa lạ": lambda s: s.update({CID: 1}),
            "tên trường lạ": lambda s: s["batch:L1"].update({CID: 1}),
        }.items():
            export = ledger_export()
            edit(export["state"])
            export["key_count"] = len(export["state"])
            with self.subTest(name):
                code, report, text = self.run_tool(export)
                self.assertEqual(code, 1)
                for word in ("officer-secret", "x509"):
                    self.assertNotIn(word, report.decode() + text)

    def test_unknown_key_reported_without_its_value(self):
        export = ledger_export()
        export["state"]["imgidx:" + "cd" * 32] = "ab" * 16         # không bao giờ được có trong public state
        export["key_count"] += 1
        report = self.assert_mismatch(export, "unknown_key", prefix="imgidx")
        self.assertNotIn("cd" * 32, json.dumps(report))

    def test_malformed_or_truncated_export_refused(self):
        whole = json.dumps(ledger_export())
        short = ledger_export()
        del short["state"]["batch:L2"]
        wrong_type = ledger_export()
        wrong_type["state"]["expectedset:S1"]["refs"] = "không phải danh sách"
        no_field = ledger_export()
        del no_field["state"]["batch:L1"]["root"]
        no_history = ledger_export()
        del no_history["history"]
        bool_count, not_finite = ledger_export(), ledger_export()
        bool_count["state"]["batch:L1"]["count"] = True
        not_finite["state"]["batch:L1"]["x"] = float("nan")
        duplicate = whole.replace('"batch:L1":', '"batch:L1": {}, "batch:L1":', 1)
        for name, export in {"cắt giữa chừng": whole[:-40].encode(), "thiếu khóa so với key_count": short,
                             "sai kiểu": wrong_type, "thiếu trường": no_field, "thiếu history": no_history,
                             "count là bool": bool_count, "NaN": not_finite, "khóa JSON lặp": duplicate.encode(), "không phải object": b"[]",
                             "không phải UTF-8": b"\xff\xfe"}.items():
            with self.subTest(name):
                self.assert_refused(export)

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
