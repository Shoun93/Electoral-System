"""Kiểm tra tĩnh cấu hình SmartBFT 4 orderer cho Hyperledger Fabric 3.1.5 (NOT RUN trên Fabric thật)."""
import os
import re
import unittest

import yaml

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(os.path.dirname(MODULE), "blockchain-ledger")
BFT_DIR = os.path.join(LEDGER, "network", "bft")

CLEANUP = """trap 'rm -rf "$TMP"' EXIT"""
DESTRUCTIVE = re.compile(
    r"network\.sh\S*\s+down|\brm\b|\brmi\b|\bprune\b|compose\s+down|\bvolume\s|\bunjoin\b|"
    r"docker\s+(container\s+)?(stop|kill)\b|\breset\b|\brollback\b"
)


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _code(script):
    return "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))


class TestSmartBFTConfig(unittest.TestCase):
    def test_files_use_lf_and_mark_not_run(self):
        names = (
            "configtx.yaml",
            "crypto-config-orderer-bft.yaml",
            "compose-bft-orderers.yaml",
            "setup_bft_channel.sh",
            "deploy_ccaas_bft.sh",
            "README.md",
        )
        for name in names:
            text = _read(os.path.join(BFT_DIR, name))
            with self.subTest(name):
                self.assertNotIn("\r\n", text, f"{name} must use LF line endings")
                self.assertIn("NOT RUN", "\n".join(text.splitlines()[:8]))

    def test_configtx_has_valid_smartbft_four_consenters(self):
        data = yaml.safe_load(_read(os.path.join(BFT_DIR, "configtx.yaml")))
        self.assertTrue(data["Capabilities"]["Channel"]["V3_0"])
        self.assertTrue(data["Capabilities"]["Orderer"]["V3_0"])
        self.assertTrue(data["Capabilities"]["Application"]["V2_5"])

        orderer = data["Orderer"]
        self.assertEqual(orderer["OrdererType"], "BFT")

        consenters = orderer["ConsenterMapping"]
        self.assertEqual(len(consenters), 4)
        self.assertEqual([c["ID"] for c in consenters], [1, 2, 3, 4])
        hosts = [c["Host"] for c in consenters]
        ports = [c["Port"] for c in consenters]
        self.assertEqual(len(set(hosts)), 4)
        self.assertEqual(len(set(ports)), 4)
        self.assertEqual(orderer["Addresses"], [f"{c['Host']}:{c['Port']}" for c in consenters])
        for c in consenters:
            self.assertEqual(c["MSPID"], "OrdererMSP")
            self.assertTrue(c["Identity"])
            self.assertTrue(c["ClientTLSCert"])
            self.assertTrue(c["ServerTLSCert"])

        bft = orderer["SmartBFT"]
        for key in (
            "RequestBatchMaxCount",
            "RequestBatchMaxBytes",
            "RequestBatchMaxInterval",
            "ViewChangeTimeout",
            "LeaderHeartbeatTimeout",
            "LeaderHeartbeatCount",
            "CollectTimeout",
            "SyncOnStart",
        ):
            self.assertIn(key, bft)

        profile = data["Profiles"]["ElectionBFTChannel"]
        app_orgs = [o["ID"] for o in profile["Application"]["Organizations"]]
        self.assertEqual(app_orgs, ["Org1MSP", "Org2MSP", "Org3MSP"])
        ord_orgs = [o["ID"] for o in profile["Orderer"]["Organizations"]]
        self.assertEqual(ord_orgs, ["OrdererMSP"])

    def test_crypto_and_compose_match_configtx(self):
        configtx = yaml.safe_load(_read(os.path.join(BFT_DIR, "configtx.yaml")))
        expected_hosts = [c["Host"] for c in configtx["Orderer"]["ConsenterMapping"]]

        crypto = yaml.safe_load(_read(os.path.join(BFT_DIR, "crypto-config-orderer-bft.yaml")))
        specs = crypto["OrdererOrgs"][0]["Specs"]
        domain = crypto["OrdererOrgs"][0]["Domain"]
        self.assertEqual([f"{s['Hostname']}.{domain}" for s in specs], expected_hosts)

        compose = yaml.safe_load(_read(os.path.join(BFT_DIR, "compose-bft-orderers.yaml")))
        services = compose["services"]
        self.assertEqual(sorted(services.keys()), sorted(expected_hosts))
        for host in expected_hosts:
            svc = services[host]
            self.assertEqual(svc["image"], "hyperledger/fabric-orderer:3.1.5")
            env = set(svc["environment"])
            self.assertIn("ORDERER_CHANNELPARTICIPATION_ENABLED=true", env)
            self.assertIn("ORDERER_GENERAL_BOOTSTRAPMETHOD=none", env)
            self.assertIn("ORDERER_GENERAL_TLS_ENABLED=true", env)
            self.assertIn("ORDERER_ADMIN_TLS_ENABLED=true", env)

    def test_shell_scripts_are_safe_and_match_policies(self):
        base_deploy = _read(os.path.join(LEDGER, "network", "deploy_ccaas.sh"))
        policy_re = re.compile(r'^POLICY=".*"$', re.M)
        expected_policy = policy_re.findall(base_deploy)

        for name in ("setup_bft_channel.sh", "deploy_ccaas_bft.sh"):
            script = _read(os.path.join(BFT_DIR, name))
            with self.subTest(name):
                self.assertIn("set -euo pipefail", script)
                self.assertEqual(script.count(CLEANUP), 1)
                self.assertIsNone(DESTRUCTIVE.search(_code(script.replace(CLEANUP, ""))))

        deploy_bft = _read(os.path.join(BFT_DIR, "deploy_ccaas_bft.sh"))
        self.assertEqual(policy_re.findall(deploy_bft), expected_policy)
        self.assertIn('COLL="$CC_DIR/collections.json"', deploy_bft)
        self.assertIn('--signature-policy "$POLICY" --collections-config "$COLL"', deploy_bft)


if __name__ == "__main__":
    unittest.main()
