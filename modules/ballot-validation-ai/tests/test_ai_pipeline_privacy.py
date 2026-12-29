"""Kiểm thử đơn vị cho nhóm AI Pipeline & Privacy:
  - I01a — Python integration (fabric_integration.py, commitment.py, merkle.py)
  - A01  — Secret handling fail-closed (secrets_store.py)
  - A02  — Privacy & unlinkability (privacy.py, hashchain.py)

Chạy độc lập (chỉ cần stdlib + cryptography):
  python -m unittest tests/test_ai_pipeline_privacy.py -v
"""
import base64
import json
import os
import sys
import tempfile
import unittest

from cryptography.fernet import Fernet

MODULE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(MODULE_DIR, "src"))

import commitment as cm                 # noqa: E402
import fabric_integration as fi         # noqa: E402
import merkle                           # noqa: E402
import privacy                          # noqa: E402
import secrets_store as sec             # noqa: E402
from hashchain import HashChain         # noqa: E402


def _make_sample_records(n=4):
    preds = ["valid", "blank", "erased", "PENDING_REVIEW"]
    recs = []
    for i in range(n):
        pid = cm.new_pseudo_id()
        salt = cm.new_salt()
        pred = preds[i % len(preds)]
        conf = round(0.5 + 0.1 * (i % 5), 4)
        img_sha = f"{i:064x}"
        c_hex = cm.commit_hash(salt, pid, pred, conf, img_sha)
        recs.append({
            "commit": c_hex,
            "pseudo_id": pid,
            "pred": pred,
            "conf": conf,
            "image_sha256": img_sha,
            "salt": salt,
        })
    return recs


class TestI01aPythonIntegration(unittest.TestCase):
    def test_record_ballot_payload_matches_go_vector(self):
        salt = b"k" * 32
        payload = fi.build_record_ballot_payload("ab" * 16, "valid", 0.9823, "cd" * 32, salt)
        self.assertEqual(payload["function"], "RecordBallot")
        self.assertEqual(payload["commit"], "cbb6bef131f0adf80dd5a53b9d458a0ea9ac09900675af50479834b432be790a")
        self.assertEqual(payload["args"], ["ab" * 16, payload["commit"]])
        decoded_salt = base64.b64decode(payload["transient"]["salt"])
        self.assertEqual(decoded_salt, salt)
        decoded_rec = json.loads(base64.b64decode(payload["transient"]["record"]).decode("utf-8"))
        self.assertEqual(decoded_rec, {"conf": "0.9823", "imageSha256": "cd" * 32, "pred": "valid"})

    def test_strict_lowercase_hex_enforced_pd14(self):
        with self.assertRaises(ValueError):
            cm.commit_hash(b"k" * 32, "AB" * 16, "valid", 0.9, "cd" * 32)
        with self.assertRaises(ValueError):
            merkle.root(["AB" * 32])
        with self.assertRaises(ValueError):
            fi.canonical_order_refs(["CD" * 32])

    def test_canonical_order_rule_is_permutation_invariant(self):
        recs = _make_sample_records(5)
        commits = [r["commit"] for r in recs]
        batch_a = fi.build_fabric_batch(commits)
        batch_b = fi.build_fabric_batch(list(reversed(commits)))
        self.assertEqual(batch_a["refs"], sorted(commits))
        self.assertEqual(batch_a["expected_root_local_only"], batch_b["expected_root_local_only"])
        self.assertEqual(batch_a["batch_id"], batch_b["batch_id"])
        self.assertTrue(fi.verify_batch_parity(batch_a))

    def test_duplicate_refs_and_unsorted_batch_rejected(self):
        c1 = "11" * 32
        c2 = "22" * 32
        with self.assertRaises(ValueError):
            fi.canonical_order_refs([c1, c1])
        batch = fi.build_fabric_batch([c1, c2])
        tampered = dict(batch, refs=[c2, c1])
        with self.assertRaises(ValueError):
            fi.verify_batch_parity(tampered)

    def test_register_expected_ballots_args_ordered(self):
        c1, c2 = "ff" * 32, "00" * 32
        out = fi.build_register_expected_ballots_args("set-001", [c1, c2])
        self.assertEqual(out["function"], "RegisterExpectedBallots")
        self.assertEqual(json.loads(out["args"][1]), [c2, c1])


class TestA01SecretHandling(unittest.TestCase):
    def test_secrets_dir_inside_git_worktree_refused(self):
        with self.assertRaises(sec.SecretPathError):
            sec.resolve_secrets_dir(MODULE_DIR)

    def test_t_fc_06_no_fallback_key_code(self):
        sources = [os.path.join(MODULE_DIR, "main.py"), os.path.join(MODULE_DIR, "predict.py")]
        src = os.path.join(MODULE_DIR, "src")
        sources += [os.path.join(src, n) for n in os.listdir(src) if n.endswith(".py")]
        for path in sources:
            with open(path, encoding="utf-8") as fh:
                self.assertNotRegex(fh.read(), "FALLBACK_KEY_SUFFIX|detect_legacy_fallback_keys", path)


class TestA02PrivacyAndUnlinkability(unittest.TestCase):
    def test_pd05a_synthetic_only_policy(self):
        self.assertTrue(privacy.check_synthetic_only_policy("SYNTHETIC_RESEARCH_ONLY"))
        with self.assertRaises(privacy.PrivacyPolicyError):
            privacy.check_synthetic_only_policy("REAL_ELECTION")
        with self.assertRaises(privacy.PrivacyPolicyError):
            privacy.check_synthetic_only_policy(None)

    def test_pd06a_forbids_filename_pseudo_id_map_and_filename_leak(self):
        with self.assertRaises(privacy.UnlinkabilityViolationError):
            privacy.check_no_filename_pseudo_id_map({"filename": "0001.png", "pseudo_id": "ab" * 16})
        with self.assertRaises(privacy.UnlinkabilityViolationError):
            privacy.check_no_filename_pseudo_id_map({"note": "ballot_0042.png"}, known_filenames=["ballot_0042.png"])

    def test_hashchain_rejects_plaintext_and_accepts_commitment_only(self):
        chain_plain = HashChain(difficulty=1)
        chain_plain.add_record({"ballot_id": "ab" * 16, "pred": "valid", "conf": 0.95, "image_sha256": "cd" * 32})
        with self.assertRaises(privacy.UnlinkabilityViolationError):
            privacy.check_hashchain_no_plaintext([b.to_dict() for b in chain_plain.blocks])

        batch = fi.build_fabric_batch([r["commit"] for r in _make_sample_records(3)])
        chain_priv = HashChain(difficulty=1)
        for c_hex in batch["refs"]:
            chain_priv.add_ballot_commitment(c_hex, batch_id=batch["batch_id"])
        self.assertTrue(chain_priv.verify())
        report = privacy.audit_run_privacy(batch, [b.to_dict() for b in chain_priv.blocks],
                                           known_filenames=["0.png", "1.png", "2.png"])
        self.assertTrue(report["hashchain_no_plaintext_ok"])
        self.assertTrue(report["no_filename_pseudo_id_map_ok"])

    def test_image_extensions_cover_predict(self):
        import predict
        self.assertLessEqual(set(predict.EXTS), set(privacy.IMAGE_EXTS))

    def test_identity_key_and_linking_key_in_one_branch(self):
        for name, obj in (("link nằm dưới", {"name": "x", "rows": [{"commit": "c"}]}),
                          ("định danh nằm dưới", {"refs": [{"meta": {"cccd": "x"}}]}),
                          ("tên ảnh cùng cấp", {"a.png": 1, "commit": "c"}),
                          ("tên ảnh ở trên", {"Ballot_7.JPEG": {"pseudo_id": "p"}}),
                          ("tên ảnh ở dưới", {"commits": {"a.tif": "c"}}),
                          ("tên ảnh, link ở nhánh con", {"a.bmp": 1, "x": [{"refs": []}]})):
            with self.subTest(name), self.assertRaises(privacy.UnlinkabilityViolationError) as caught:
                privacy.check_no_filename_pseudo_id_map(obj)
            self.assertNotRegex(str(caught.exception).lower(), r"a\.(png|tif|bmp)|ballot_7")
        for name, obj in (("hai phần tử riêng", [{"name": "x"}, {"commit": "c"}]),
                          ("hai nhánh anh em", {"a": {"file": "x", "b.png": 1}, "b": {"commit": "c"}}),
                          ("tên ảnh không kèm link", {"a.png": {"size": 1}})):
            with self.subTest(name):
                self.assertTrue(privacy.check_no_filename_pseudo_id_map(obj))
        with self.assertRaises(privacy.UnlinkabilityViolationError) as caught:
            privacy.check_no_filename_pseudo_id_map({"note": "ballot_0042.png"}, known_filenames=["ballot_0042.png"])
        self.assertNotIn("ballot_0042", str(caught.exception))

    def test_hashchain_values_and_block_keys_are_closed(self):
        chain = HashChain(difficulty=1)
        chain.add_record({"type": "model_anchor", "evaluation_label": privacy.EVALUATION_LABEL,
                          **{n + "_sha256": "cd" * 32 for n in ("hybrid_c45", "mark_cnn", "stray_template", "manifest")}})
        chain.add_ballot_commitment("ab" * 32, batch_id="observed-test-1-abc")
        genesis, anchor, ballot = good = [b.to_dict() for b in chain.blocks]
        self.assertTrue(privacy.check_hashchain_no_plaintext(good))
        data = ballot["data"]
        bad = {"batch_id object": [genesis, {"data": dict(data, batch_id={"salt": "SECRET"})}],
               "batch_id tên file": [genesis, {"data": dict(data, batch_id="SECRET.png")}],
               "batch_id None": [genesis, {"data": dict(data, batch_id=None)}],
               "nhãn tự do": [genesis, {"data": dict(anchor["data"], evaluation_label="SECRET")}],
               "khóa thừa cạnh data": [genesis, dict(ballot, SECRET=1)],
               "khóa thừa ở genesis": [dict(genesis, salt="SECRET")]}
        for name, blocks in bad.items():
            with self.subTest(name), self.assertRaises(privacy.UnlinkabilityViolationError) as caught:
                privacy.check_hashchain_no_plaintext(blocks)
            self.assertNotIn("SECRET", str(caught.exception))

    def test_hashchain_block_lists_are_closed(self):
        genesis = {"data": {"genesis": True}}
        ballot = {"type": "ballot_commitment", "commit": "ab" * 32}
        anchor = {"type": "model_anchor", "evaluation_label": privacy.EVALUATION_LABEL,
                  **{n + "_sha256": "cd" * 32 for n in ("hybrid_c45", "mark_cnn", "stray_template", "manifest")}}
        good = [genesis, {"data": anchor}, {"data": ballot}, {"data": dict(ballot, batch_id="b")}]
        self.assertTrue(privacy.check_hashchain_no_plaintext(good))
        self.assertTrue(privacy.check_hashchain_no_plaintext(HashChain(difficulty=1).blocks))
        bad_blocks = {
            "không phải dict": "SECRET", "không có data": {"index": 1}, "data không phải dict": {"data": "SECRET"},
            "genesis ở giữa": genesis, "genesis kèm dữ liệu": {"data": {"genesis": True, "pred": "SECRET"}},
            "genesis giả trong phiếu": {"data": dict(ballot, genesis=True)},
            "phiếu thừa trường": {"data": dict(ballot, SECRET=1)},
            "phiếu thiếu commit": {"data": {"type": "ballot_commitment"}},
            "anchor thừa trường": {"data": dict(anchor, SECRET=1)},
            "anchor thiếu trường": {"data": {"type": "model_anchor"}},
            "loại khác": {"data": {"type": "SECRET"}}, "không có loại": {"data": {}},
        }
        for name, block in bad_blocks.items():
            with self.subTest(name), self.assertRaises(privacy.UnlinkabilityViolationError) as caught:
                privacy.check_hashchain_no_plaintext([genesis, block])
            self.assertNotIn("SECRET", str(caught.exception))
        with self.subTest("hash sai định dạng"), self.assertRaises(ValueError) as caught:
            privacy.check_hashchain_no_plaintext([genesis, {"data": dict(anchor, mark_cnn_sha256="SECRET")}])
        self.assertNotIn("SECRET", str(caught.exception))
        for name, first in (("thiếu genesis", {"data": ballot}), ("genesis là 1", {"data": {"genesis": 1}}),
                            ("genesis thừa trường", {"data": {"genesis": True, "note": "SECRET"}})):
            with self.subTest(name), self.assertRaises(privacy.UnlinkabilityViolationError):
                privacy.check_hashchain_no_plaintext([first])


if __name__ == "__main__":
    unittest.main()
