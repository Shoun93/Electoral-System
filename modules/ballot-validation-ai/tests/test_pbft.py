"""Unit tests cho module đồng thuận PBFT cục bộ (src/pbft.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from pbft import FaultMode, PBFTBallotLedger, PBFTCluster, PBFTConsensusError


def _commit(ch: str) -> str:
    return ch * 64


class TestPBFTConsensus(unittest.TestCase):
    def test_normal_case_four_honest_replicas(self):
        ledger = PBFTBallotLedger(n=4)
        b1 = ledger.add_ballot_commitment(_commit("a"), batch_id="batch_1", timestamp=1.0)
        b2 = ledger.add_ballot_commitment(_commit("b"), batch_id="batch_1", timestamp=2.0)

        self.assertEqual((b1.index, b2.index), (1, 2))
        self.assertEqual(b1.view, 0)
        self.assertEqual(b2.prev_hash, b1.hash)
        self.assertGreaterEqual(len(b1.commit_certificate), 3)
        self.assertGreaterEqual(len(b2.commit_certificate), 3)
        self.assertTrue(ledger.verify_cluster())

        for replica in ledger.replicas:
            self.assertEqual(len(replica.chain), 3)
            self.assertEqual([b.hash for b in replica.chain], [b.hash for b in ledger.replicas[0].chain])

    def test_tolerates_one_crashed_backup(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={3: FaultMode.CRASH})
        blk = ledger.add_ballot_commitment(_commit("1"), timestamp=10.0)

        self.assertEqual(blk.view, 0)
        self.assertEqual(len(blk.commit_certificate), 3)
        self.assertTrue(ledger.verify_cluster())
        self.assertEqual(len(ledger.replicas[3].chain), 1)  # node bị sập chỉ có genesis

    def test_primary_crash_triggers_view_change(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={0: FaultMode.CRASH})
        blk = ledger.add_ballot_commitment(_commit("2"), timestamp=20.0)

        self.assertEqual(blk.view, 1)
        self.assertEqual(ledger.current_view, 1)
        self.assertTrue(ledger.verify_cluster())
        self.assertEqual({entry["replica_id"] for entry in blk.commit_certificate}, {1, 2, 3})

    def test_byzantine_primary_equivocation_triggers_view_change_without_fork(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={0: FaultMode.BYZANTINE_EQUIVOCATE})
        blk = ledger.add_ballot_commitment(_commit("3"), timestamp=30.0)

        self.assertEqual(blk.view, 1)
        self.assertEqual(blk.data, {"type": "ballot_commitment", "commit": _commit("3")})
        self.assertNotIn("_byzantine_tamper", blk.data)
        self.assertTrue(ledger.verify_cluster())

    def test_byzantine_backup_tamper_cannot_corrupt_commit(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={2: FaultMode.BYZANTINE_TAMPER})
        blk = ledger.add_ballot_commitment(_commit("4"), timestamp=40.0)

        self.assertEqual(blk.view, 0)
        self.assertEqual(blk.data["commit"], _commit("4"))
        self.assertEqual({entry["replica_id"] for entry in blk.commit_certificate}, {0, 1, 3})
        self.assertTrue(ledger.verify_cluster())

    def test_byzantine_backup_forged_mac_is_rejected(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={2: FaultMode.BYZANTINE_FORGE_MAC})
        blk = ledger.add_ballot_commitment(_commit("5"), timestamp=50.0)

        self.assertEqual(blk.view, 0)
        self.assertNotIn(2, {entry["replica_id"] for entry in blk.commit_certificate})
        self.assertTrue(ledger.verify_cluster())

    def test_more_than_f_faults_fails_closed(self):
        ledger = PBFTBallotLedger(n=4, fault_modes={0: FaultMode.CRASH, 1: FaultMode.CRASH})
        with self.assertRaises(PBFTConsensusError):
            ledger.add_ballot_commitment(_commit("6"), timestamp=60.0)

        for replica in ledger.replicas:
            self.assertEqual(len(replica.chain), 1)  # không ghi block dở dang

    def test_tamper_detection_on_data_and_certificate(self):
        ledger = PBFTBallotLedger(n=4)
        ledger.add_ballot_commitment(_commit("7"), timestamp=70.0)
        self.assertTrue(ledger.verify_cluster())

        ledger.replicas[0].chain[1].data["commit"] = _commit("8")
        self.assertFalse(ledger.replicas[0].verify_chain())
        self.assertFalse(ledger.verify_cluster())

        ledger2 = PBFTBallotLedger(n=4)
        ledger2.add_ballot_commitment(_commit("9"), timestamp=80.0)
        ledger2.replicas[1].chain[1].commit_certificate.pop()
        self.assertFalse(ledger2.replicas[1].verify_chain())
        self.assertFalse(ledger2.verify_cluster())

    def test_a02_rejects_invalid_commitment_strings(self):
        ledger = PBFTBallotLedger(n=4)
        for bad in ("A" * 64, "a" * 63, "g" * 64, "ballot_001.png", "", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ledger.add_ballot_commitment(bad)  # type: ignore[arg-type]

        blk = ledger.add_ballot_commitment(_commit("f"), batch_id="batch_x", timestamp=90.0)
        self.assertEqual(set(blk.data.keys()), {"type", "commit", "batch_id"})
        for forbidden in ("filename", "pred", "conf", "image_sha256", "salt"):
            self.assertNotIn(forbidden, blk.data)

    def test_seven_node_cluster_tolerates_two_simultaneous_faults(self):
        ledger = PBFTBallotLedger(
            n=7,
            fault_modes={0: FaultMode.CRASH, 4: FaultMode.BYZANTINE_TAMPER},
        )
        blk = ledger.add_ballot_commitment(_commit("c"), timestamp=100.0)

        self.assertEqual(ledger.f, 2)
        self.assertEqual(ledger.quorum, 5)
        self.assertEqual(blk.view, 1)
        self.assertGreaterEqual(len(blk.commit_certificate), 5)
        self.assertTrue(ledger.verify_cluster())

    def test_minimum_cluster_size_enforced(self):
        with self.assertRaises(ValueError):
            PBFTCluster(n=3)


if __name__ == "__main__":
    unittest.main()
