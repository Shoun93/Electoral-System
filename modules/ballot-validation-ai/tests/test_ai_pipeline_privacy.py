"""Kiểm thử đơn vị cho nhóm AI Pipeline & Privacy:
  - I01a — Python integration (fabric_integration.py, commitment.py, merkle.py)
  - A01  — Secret handling fail-closed (secrets_store.py)
  - A02  — Privacy & unlinkability (privacy.py, hashchain.py)
  - Commitment-opening store (opening_store.py)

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
import opening_store as opstore         # noqa: E402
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
    def setUp(self):
        self._orig_key = os.environ.get(sec.ENV_KEY_VAR)
        self._orig_dir = os.environ.get(sec.ENV_SECRETS_DIR_VAR)

    def tearDown(self):
        if self._orig_key is None:
            os.environ.pop(sec.ENV_KEY_VAR, None)
        else:
            os.environ[sec.ENV_KEY_VAR] = self._orig_key
        if self._orig_dir is None:
            os.environ.pop(sec.ENV_SECRETS_DIR_VAR, None)
        else:
            os.environ[sec.ENV_SECRETS_DIR_VAR] = self._orig_dir

    def test_fail_closed_without_env_key_no_fallback_written(self):
        os.environ.pop(sec.ENV_KEY_VAR, None)
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "salts.enc")
            with self.assertRaises(sec.SecretKeyError):
                sec.encrypt_salts({"ab" * 16: "cd" * 32}, out_path)
            self.assertEqual(os.listdir(d), [])

    def test_rejects_path_inside_git_worktree_aac01(self):
        os.environ[sec.ENV_KEY_VAR] = Fernet.generate_key().decode()
        in_repo_path = os.path.join(MODULE_DIR, "results", "should_not_write.enc")
        with self.assertRaises(sec.SecretPathError):
            sec.encrypt_salts({"ab" * 16: "cd" * 32}, in_repo_path)
        os.environ[sec.ENV_SECRETS_DIR_VAR] = MODULE_DIR
        with self.assertRaises(sec.SecretPathError):
            sec.resolve_secrets_dir()

    def test_roundtrip_metadata_and_wrong_key_fail_closed(self):
        key1 = Fernet.generate_key().decode()
        key2 = Fernet.generate_key().decode()
        os.environ[sec.ENV_KEY_VAR] = key1
        salts = {"bb" * 16: "11" * 32, "aa" * 16: "22" * 32}
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "salts.enc")
            meta = sec.encrypt_salts(salts, out_path, run_id="run-test-1")
            self.assertTrue(meta["used_env_key"])
            self.assertEqual(meta["retention_status"], sec.RETENTION_STATUS_UNRESOLVED)
            self.assertEqual(sorted(os.listdir(d)), ["salts.enc", "salts.enc.meta.json"])
            with open(out_path, "rb") as fh:
                raw_ct = fh.read()
            self.assertNotIn(b"11111111", raw_ct)
            with open(out_path + ".meta.json", encoding="utf-8") as fh:
                meta_disk = json.load(fh)
            self.assertNotIn(key1, json.dumps(meta_disk))
            self.assertEqual(sec.decrypt_salts(out_path), salts)
            os.environ[sec.ENV_KEY_VAR] = key2
            with self.assertRaises(sec.SecretKeyError):
                sec.decrypt_salts(out_path)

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
        chain_plain.add_ballot("ab" * 16, "valid", 0.95, image_sha256="cd" * 32)
        with self.assertRaises(privacy.UnlinkabilityViolationError):
            privacy.check_hashchain_no_plaintext([b.to_dict() for b in chain_plain.blocks])

        recs = _make_sample_records(3)
        ordered = privacy.unlinkable_ballot_records(recs)
        batch = fi.build_fabric_batch([r["commit"] for r in ordered])
        chain_priv = HashChain(difficulty=1)
        for c_hex in batch["refs"]:
            chain_priv.add_ballot_commitment(c_hex, batch_id=batch["batch_id"])
        self.assertTrue(chain_priv.verify())
        report = privacy.audit_run_privacy(batch, [b.to_dict() for b in chain_priv.blocks],
                                           known_filenames=["0.png", "1.png", "2.png"])
        self.assertTrue(report["hashchain_no_plaintext_ok"])
        self.assertTrue(report["no_filename_pseudo_id_map_ok"])


class TestCommitmentOpeningStore(unittest.TestCase):
    def setUp(self):
        self._orig_key = os.environ.get(sec.ENV_KEY_VAR)
        os.environ[sec.ENV_KEY_VAR] = Fernet.generate_key().decode()

    def tearDown(self):
        if self._orig_key is None:
            os.environ.pop(sec.ENV_KEY_VAR, None)
        else:
            os.environ[sec.ENV_KEY_VAR] = self._orig_key

    def test_single_open_dual_control_and_audit_chain(self):
        recs = _make_sample_records(3)
        target = recs[1]
        with tempfile.TemporaryDirectory() as d:
            store_path = os.path.join(d, "opening_store.enc")
            store = opstore.CommitmentOpeningStore.create(store_path, recs, run_id="run-open-1")
            opened = store.open_commitment(
                target["commit"],
                requester_id="user-officer-01",
                requester_role="counting_officer",
                approver_id="user-supervisor-02",
                approver_role="supervisor",
                case_ref="CASE-20261222-AUDIT01",
                reason_code="SYNTHETIC_AUDIT_VERIFICATION",
            )
            self.assertTrue(opened["verified"])
            self.assertEqual(opened["pseudo_id"], target["pseudo_id"])
            self.assertEqual(opened["salt_hex"], target["salt"].hex())
            self.assertEqual(store.verify_audit_trail(), 1)
            with open(store.audit_log_path, encoding="utf-8") as fh:
                audit_text = fh.read()
            self.assertNotIn(target["salt"].hex(), audit_text)
            self.assertNotIn(target["pseudo_id"], audit_text)

    def test_unlinkable_records_idempotent_and_feeds_opening_store(self):
        raw_records = _make_sample_records(3)
        ordered = privacy.unlinkable_ballot_records(raw_records)
        self.assertEqual(privacy.unlinkable_ballot_records(ordered), ordered)

        target = ordered[0]
        with tempfile.TemporaryDirectory() as d:
            store_path = os.path.join(d, "opening_store.enc")
            store = opstore.CommitmentOpeningStore.create(store_path, ordered, run_id="run-idempotent-1")
            opened = store.open_commitment(
                target["commit"],
                requester_id="user-officer-01",
                requester_role="counting_officer",
                approver_id="user-supervisor-02",
                approver_role="supervisor",
                case_ref="CASE-20261222-IDEMP01",
                reason_code="SYNTHETIC_AUDIT_VERIFICATION",
            )
            self.assertTrue(opened["verified"])
            self.assertEqual(opened["salt_hex"], target["salt_hex"])

        # Missing both salt and salt_hex raises ValueError
        missing = dict(ordered[0])
        missing.pop("salt_hex")
        with self.assertRaises(ValueError):
            privacy.unlinkable_ballot_records([missing])

        # Mismatched salt and salt_hex raises ValueError
        mismatched = dict(ordered[0], salt=b"\x00" * cm.SALT_SIZE)
        with self.assertRaises(ValueError):
            privacy.unlinkable_ballot_records([mismatched])

    def test_lb_open_blocks_real_election_and_dual_control_enforced(self):
        recs = _make_sample_records(2)
        target = recs[0]
        with tempfile.TemporaryDirectory() as d:
            store_path = os.path.join(d, "opening_store.enc")
            store = opstore.CommitmentOpeningStore.create(store_path, recs, run_id="run-open-2")

            # LB-OPEN: real election blocked
            with self.assertRaises(opstore.OpeningPolicyError):
                store.open_commitment(
                    target["commit"],
                    requester_id="u1", requester_role="counting_officer",
                    approver_id="u2", approver_role="supervisor",
                    case_ref="CASE-20261222-REAL01",
                    reason_code="SYNTHETIC_AUDIT_VERIFICATION",
                    data_scope="REAL_ELECTION",
                )

            # Dual control: same actor blocked
            with self.assertRaises(opstore.DualControlError):
                store.open_commitment(
                    target["commit"],
                    requester_id="u1", requester_role="counting_officer",
                    approver_id="u1", approver_role="supervisor",
                    case_ref="CASE-20261222-SELF01",
                    reason_code="SYNTHETIC_AUDIT_VERIFICATION",
                )

            # Opaque case_ref: PII/filename blocked
            with self.assertRaises(opstore.OpeningPolicyError):
                store.open_commitment(
                    target["commit"],
                    requester_id="u1", requester_role="counting_officer",
                    approver_id="u2", approver_role="supervisor",
                    case_ref="voter_nguyen_001.png",
                    reason_code="SYNTHETIC_AUDIT_VERIFICATION",
                )

            # All 3 denied attempts logged and hash-chained
            self.assertEqual(store.verify_audit_trail(), 3)

            # Tampering with audit log is detected
            with open(store.audit_log_path, encoding="utf-8") as fh:
                lines = fh.readlines()
            first = json.loads(lines[0])
            first["outcome"] = "APPROVED"
            lines[0] = json.dumps(first) + "\n"
            with open(store.audit_log_path, "w", encoding="utf-8") as fh:
                fh.writelines(lines)
            with self.assertRaises(opstore.AuditLogTamperError):
                store.verify_audit_trail()


if __name__ == "__main__":
    unittest.main()
