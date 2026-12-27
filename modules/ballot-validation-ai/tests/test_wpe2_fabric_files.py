"""WP-E2, static part, NOT RUN: the CCaaS deployment and benchmark files. No Docker, Fabric or Node is used here."""
import json
import os
import re
import shutil
import subprocess
import tempfile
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

    def test_network_scripts_are_executable(self):
        # The documented commands run these directly. os.access(X_OK) is always true on Windows: red only on Linux.
        scripts = [os.path.join(top, name) for top, _, names in os.walk(os.path.join(LEDGER, "network"))
                   for name in names if name.endswith(".sh")]
        self.assertIn("deploy.sh", map(os.path.basename, scripts))
        for path in scripts:
            with self.subTest(os.path.basename(path)):
                self.assertTrue(os.access(path, os.X_OK), "git update-index --chmod=+x")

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


# Fake peer and docker: they log each call and keep just enough state. The approve messages are those of
# fabric v3.1.5 core/chaincode/lifecycle/lifecycle.go.
FAKE_PEER = r'''#!/bin/bash
echo "peer $CORE_PEER_LOCALMSPID $*" >>"$S/log"
seq=$(sed -n 's/.*--sequence \([0-9]*\).*/\1/p' <<<"$*")
case "$3" in
  calculatepackageid) echo "ballot_1.0:$(sha256sum "$4" | cut -c1-64)" ;;
  install) tar -tzf "$4" >>"$S/names"; tar -xzOf "$4" code.tar.gz | tar -xzO >>"$S/connections" ;;
  approveformyorg)
    f="$S/approved-$CORE_PEER_LOCALMSPID"
    if [[ -e $f ]]; then
      echo "Error: attempted to redefine uncommitted sequence ($seq) for namespace ballot with unchanged content"; exit 1
    fi
    touch "$f" ;;
  commit) [[ -e $S/fail-commit ]] && exit 1; echo "Version: 1.0, Sequence: $seq," >"$S/committed" ;;
  querycommitted) cat "$S/committed" 2>/dev/null ;;
esac
'''
FAKE_DOCKER = r'''#!/bin/bash
echo "docker $*" >>"$S/log"
case "$1 $2" in
  "image inspect") echo sha256:img ;;
  "container inspect")
    name=${@: -1}; [[ -e $S/$name ]] || exit 1
    echo "sha256:img $(cat "$S/$name")" ;;
  "run -d") printf '%s\n' "$@" | grep '^CORE_CHAINCODE_ID_NAME=' >"$S/$4" ;;
esac
'''


@unittest.skipIf(os.name == "nt", "script cần bash POSIX")
class TestDeployScriptWithFakes(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        net = "test-network/organizations"
        files = ["config/core.yaml", f"{net}/ordererOrganizations/example.com/orderers/orderer.example.com/msp/"
                 "tlscacerts/tlsca.example.com-cert.pem"]
        for n in (1, 2, 3):
            org = f"{net}/peerOrganizations/org{n}.example.com"
            files += [f"{org}/peers/peer0.org{n}.example.com/tls/ca.crt", f"{org}/users/Admin@org{n}.example.com/msp/x"]
        for path, text in [(f, "") for f in files] + [("bin/peer", FAKE_PEER), ("path/docker", FAKE_DOCKER)]:
            full = os.path.join(self.root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(full, 0o755)

    def deploy(self, *args):
        env = dict(os.environ, S=self.root, FABRIC_SAMPLES=self.root,
                   PATH=os.path.join(self.root, "path") + os.pathsep + os.environ["PATH"])
        return subprocess.run(["bash", os.path.join(LEDGER, "network/deploy_ccaas.sh"), *args], env=env,
                              capture_output=True, text=True, timeout=60, encoding="utf-8")

    def lines(self, name="log"):
        with open(os.path.join(self.root, name), encoding="utf-8") as f:
            return f.read().splitlines()

    def count(self, needle):
        return sum(needle in line for line in self.lines())

    def test_sequence_package_and_containers(self):
        result = self.deploy("3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.count("chaincode install"), self.count("approveformyorg"),
                          self.count("chaincode commit ")), (3, 3, 1))
        self.assertEqual(self.count("--sequence 3 "), 4)
        self.assertEqual(self.count("CHAINCODE_SERVER_ADDRESS=0.0.0.0:9999"), 3)
        self.assertEqual(self.lines("names"), ["metadata.json", "code.tar.gz"] * 3)
        with open(os.path.join(self.root, "connections"), encoding="utf-8") as f:
            for n in (1, 2, 3):
                f.seek(0)
                self.assertIn(f"ballot-ccaas-org{n}-seq3:9999", f.read())

    def test_rerun_after_a_partial_run_and_after_a_commit(self):
        flag = os.path.join(self.root, "fail-commit")
        open(flag, "w", encoding="utf-8").close()
        self.assertNotEqual(self.deploy().returncode, 0)
        os.remove(flag)
        for _ in range(2):  # sau lần dở dang, rồi sau khi đã commit
            result = self.deploy()
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.count("chaincode commit "), 2)  # lần hỏng và lần thành công
        self.assertEqual(self.count("docker run "), 3)
        self.assertEqual(self.count("docker start "), 6)

    def test_other_approval_error_and_other_container_stop_the_script(self):
        with open(os.path.join(self.root, "bin/peer"), "w", encoding="utf-8") as f:
            f.write(FAKE_PEER.replace("with unchanged content", "for another reason").replace("[[ -e $f ]]", "true"))
        result = self.deploy()
        self.assertEqual((result.returncode, self.count("chaincode commit ")), (1, 0))
        with open(os.path.join(self.root, "ballot-ccaas-org1-seq1"), "w", encoding="utf-8") as f:
            f.write("CORE_CHAINCODE_ID_NAME=other")
        result = self.deploy()
        self.assertEqual(result.returncode, 1)
        self.assertIn("another image or package ID", result.stderr)

    def test_committed_definition_with_different_parameters_stops_the_script(self):
        with open(os.path.join(self.root, "bin/peer"), "w", encoding="utf-8") as f:
            f.write(FAKE_PEER.replace(
                "uncommitted sequence ($seq) for namespace ballot with unchanged content",
                "the current committed sequence ($seq) for namespace ballot with different parameters"
            ).replace("[[ -e $f ]]", "true"))
        result = self.deploy()
        self.assertEqual((result.returncode, self.count("chaincode commit ")), (1, 0))
        self.assertIn("with different parameters", result.stderr)


if __name__ == "__main__":
    unittest.main()
