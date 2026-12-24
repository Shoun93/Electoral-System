"""T-SC-01, static part: the CI and the container files install and run only what is pinned.

The checks read files only. They do not show that an install, a workflow run or an image build works.
The torch hash and the base image digests are still missing and are not checked here.
"""
import glob
import os
import re
import shutil
import tempfile
import unittest

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULE = "modules/ballot-validation-ai"
WORKFLOW = ".github/workflows/phase1-tests.yml"
DOCKERFILES = ("Dockerfile", "modules/blockchain-ledger/chaincode/ballot/Dockerfile")
SECRET_PATTERNS = ("**/.env*", "**/*.key*", "**/*.pem", "**/*SECRET*", "**/*.enc", "**/organizations", "**/electoral-local",
                   "**/*_sk", "**/*.crt", "**/*.p12", "**/*.pfx", "**/wallet")
# The only install allowed without hashes: one exact torch build, no dependencies, from the PyTorch CPU index.
TORCH_INSTALL = re.compile(r"(python -m )?pip install (--no-cache-dir )?--no-deps torch==\d+\.\d+\.\d+\+cpu "
                           r"--index-url https://download\.pytorch\.org/whl/cpu")


def _read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as stream:
        return stream.read().replace("\\\n", " ")


def _name(requirement):
    return re.sub(r"[-_.]+", "-", re.match(r"[A-Za-z0-9._-]+", requirement).group()).lower()


def _install_problems(where, script):
    for command in re.split(r"\n|&&|\|\||;", script):
        command = " ".join(command.split()).removeprefix("RUN ")
        if not re.search(r"\bpip[\d.]*\b.*\binstall\b", command) or TORCH_INSTALL.fullmatch(command):
            continue
        words = command.split()
        if not ("--require-hashes" in words and "--no-deps" in words and command.endswith("-r requirements.lock")):
            yield f"{where}: install is not locked: {command}"


def violations(root):
    found = []

    locked = set()
    lines = [line.strip() for line in _read(root, f"{MODULE}/requirements.lock").splitlines()]
    if "--only-binary :all:" not in lines:       # else pip may build a source archive with unhashed build tools
        found.append("lock: source archives are not excluded")
    for line in lines:
        if not line or line.startswith("#") or line == "--only-binary :all:":
            continue
        if re.fullmatch(r"[A-Za-z0-9._-]+==[A-Za-z0-9.+!]+(\s+--hash=sha256:[0-9a-f]{64})+", line):
            locked.add(_name(line))
        else:
            found.append(f"lock: not an exact version with a SHA-256: {line.split()[0]}")
    for line in _read(root, f"{MODULE}/requirements.txt").split():
        if _name(line) not in locked | {"torch"}:
            found.append(f"lock: {_name(line)} of requirements.txt is missing")

    for path in sorted(glob.glob(os.path.join(root, ".github/workflows/*.y*ml"))):
        where = os.path.basename(path)
        workflow = yaml.safe_load(_read(root, path))
        if workflow.get("permissions") != {"contents": "read"}:
            found.append(f"{where}: top-level permissions are not exactly contents: read")
        for job_name, job in workflow["jobs"].items():
            if "permissions" in job:
                found.append(f"{where}: job {job_name} sets its own permissions")
            for step in [job, *job.get("steps", [])]:
                if "uses" in step and not re.fullmatch(r"[^@]+@[0-9a-f]{40}", step["uses"]):
                    found.append(f"{where}: action is not pinned to a commit: {step['uses']}")
                found += _install_problems(where, step.get("run", ""))

    for path in DOCKERFILES:
        text = _read(root, path)
        final_stage = re.split(r"(?im)^\s*FROM\s", text)[-1]
        users = re.findall(r"(?im)^\s*USER\s+(\S+)", final_stage)
        if not users or not all(re.fullmatch(r"[1-9]\d*(:[1-9]\d*)?", user) for user in users):
            found.append(f"{path}: the final stage does not run as a numeric user other than root")
        found += _install_problems(path, text)

    ignored = [line.strip() for line in _read(root, ".dockerignore").splitlines()]
    found += [f".dockerignore: pattern is missing: {p}" for p in SECRET_PATTERNS if p not in ignored]
    found += [f".dockerignore: exception re-includes files: {line}" for line in ignored if line.startswith("!")]
    return found


# (file, pattern, replacement): each one must be reported.
MUTANTS = {
    "action by tag": (WORKFLOW, r"actions/checkout@[0-9a-f]{40}", "actions/checkout@v4"),
    "no permissions block": (WORKFLOW, r"(?m)^permissions:\n  contents: read\n", ""),
    "wider permissions": (WORKFLOW, r"contents: read", "contents: write"),
    "job permissions": (WORKFLOW, r"(?m)^  unit-tests:\n", "  unit-tests:\n    permissions: write-all\n"),
    "CI install without hashes": (WORKFLOW, r"--require-hashes ", ""),
    "extra unlocked CI install": (WORKFLOW, r"python -m pip check", "python -m pip install --upgrade pip"),
    "image install without hashes": ("Dockerfile", r"--require-hashes ", ""),
    "lock entry without hash": (f"{MODULE}/requirements.lock", r"(?m)^tzdata==.*\\\n(    --hash.*\n)+", "tzdata==2026.6\n"),
    "source archives allowed": (f"{MODULE}/requirements.lock", r"(?m)^--only-binary :all:$", ""),
    "package missing from lock": (f"{MODULE}/requirements.lock", r"(?m)^numpy==.*\\\n(    --hash.*\n)+", ""),
    **{f"{kind} in {path}": (path, r"(?m)^USER .*$", new) for path in DOCKERFILES
       for kind, new in (("no USER", ""), ("USER root", "USER root"), ("USER 0", "USER 0"))},
    **{f"no {p} in .dockerignore": (".dockerignore", rf"(?m)^{re.escape(p)}$", "") for p in SECRET_PATTERNS},
}


class TestSupplyChain(unittest.TestCase):
    def test_t_sc_01_repository_files(self):
        self.assertEqual(violations(REPO), [])

    def test_t_sc_01_each_weakening_is_reported(self):
        files = [WORKFLOW, ".dockerignore", f"{MODULE}/requirements.lock", f"{MODULE}/requirements.txt", *DOCKERFILES]
        for label, (path, pattern, new) in MUTANTS.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as root:
                for name in files:
                    os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                    shutil.copy(os.path.join(REPO, name), os.path.join(root, name))
                with open(os.path.join(root, path), encoding="utf-8") as stream:
                    text, count = re.subn(pattern, new, stream.read(), count=1)
                self.assertEqual(count, 1, "the mutation did not apply")
                with open(os.path.join(root, path), "w", encoding="utf-8") as stream:
                    stream.write(text)
                self.assertNotEqual(violations(root), [])


if __name__ == "__main__":
    unittest.main()
