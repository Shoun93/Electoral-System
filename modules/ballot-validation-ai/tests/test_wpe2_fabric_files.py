"""WP-E2, static part, NOT RUN: the CCaaS deployment and benchmark files. No Docker, Fabric or Node is used here."""
import json
import os
import re
import unittest

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(os.path.dirname(MODULE), "blockchain-ledger")
NEW_FILES = ["network/deploy_ccaas.sh", "network/ccaas/connection.json.template", "network/ccaas/metadata.json"] + [
    f"benchmark/{name}" for name in (".gitignore", "package.json", "lib.js", "lib.test.js", "net.js", "net.test.js",
                                     "bench.js", "faults.js")]
# The only removal allowed: the script's own temporary folder.
CLEANUP = """trap 'rm -rf "$TMP"' EXIT"""
DESTRUCTIVE = re.compile(r"network\.sh\S*\s+down|\brm\b|\brmi\b|\bprune\b|compose\s+down|\bvolume\s|\bunjoin\b|"
                         r"docker\s+(container\s+)?(stop|kill)\b|\breset\b|\brollback\b")


def read(path):
    with open(os.path.join(LEDGER, path), encoding="utf-8") as f:
        return f.read()


def code(script):
    return "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))


class TestFabricFiles(unittest.TestCase):
    def test_connection_and_metadata_parse(self):
        connection = json.loads(read("network/ccaas/connection.json.template"))
        self.assertEqual(connection["address"], "@ADDRESS@")
        self.assertIs(connection["tls_required"], False)
        self.assertRegex(connection["dial_timeout"], r"^\d+s$")
        metadata = json.loads(read("network/ccaas/metadata.json"))
        self.assertEqual((metadata["type"], metadata["label"]), ("ccaas", "ballot_1.0"))

    def test_script_has_no_destructive_command(self):
        script = read("network/deploy_ccaas.sh")
        self.assertEqual(script.count(CLEANUP), 1)
        self.assertIn('TMP="$(mktemp -d)"', script)
        self.assertEqual(script.count("TMP="), 1)
        self.assertIn("set -euo pipefail", script)
        self.assertIsNone(DESTRUCTIVE.search(code(script.replace(CLEANUP, ""))))

    def test_policies_match_deploy_sh_and_collections(self):
        script, old = read("network/deploy_ccaas.sh"), read("network/deploy.sh")
        policy = re.compile(r'^POLICY=".*"$', re.M)
        self.assertEqual(policy.findall(script), policy.findall(old))
        self.assertEqual(len(policy.findall(script)), 1)
        self.assertIn('COLL="$CC_DIR/collections.json"', script)
        self.assertIn('--signature-policy "$POLICY" --collections-config "$COLL"', script)
        # The collection policy lives in collections.json only; the benchmark endorses with exactly those members.
        collection = json.loads(read("chaincode/ballot/collections.json"))[0]
        members = re.findall(r"'(Org\dMSP)\.peer'", collection["endorsementPolicy"]["signaturePolicy"])
        self.assertIn(f"orgs = [{', '.join(repr(m) for m in members)}]", read("benchmark/lib.js"))

    def test_every_new_file_says_not_run(self):
        for path in NEW_FILES:
            with self.subTest(path):
                self.assertIn("NOT RUN", "\n".join(read(path).splitlines()[:8]))


if __name__ == "__main__":
    unittest.main()
