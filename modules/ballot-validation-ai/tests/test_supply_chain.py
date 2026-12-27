"""T-SC-01, static part: the CI and the container files install and run only what is pinned.

The checks read files only. They do not show that an install, a workflow run or an image build works.
torch has its own lock file (hashes of two wheels: Linux x86-64 and Windows x86-64, Python 3.11) and every base
image is named with a digest. The checks see the form of a hash or digest, not that it is the right one, and they
do not check the image named by "COPY --from=".
Other ways to download or run code (for example curl, pipx, go install, apt-get) are not detected; a reviewer
must check them.
"""
import glob
import os
import posixpath
import re
import shutil
import tempfile
import unittest

import yaml
from test_h10_seed_and_context import _excluded

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULE = "modules/ballot-validation-ai"
WORKFLOW = ".github/workflows/phase1-tests.yml"
DOCKERFILES = ("Dockerfile", "modules/blockchain-ledger/chaincode/ballot/Dockerfile")
SECRET_PATTERNS = ("**/.env*", "**/*.key*", "**/*.pem", "**/*SECRET*", "**/*.enc", "**/organizations", "**/electoral-local",
                   "**/*_sk", "**/*.crt", "**/*.p12", "**/*.pfx", "**/wallet",
                   f"{MODULE}/data", f"{MODULE}/models", f"{MODULE}/results")
ACTIONS = {"actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
           "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
           "actions/setup-go@40f1582b2485089dde7abd97c1529aa768e1baff",
           "actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020"}
# The only way to install torch: from its lock file, with hashes, from the PyTorch CPU index, not from a restored cache.
TORCH_INSTALL = re.compile(r"(python -m )?pip install --no-cache-dir --require-hashes --no-deps "
                           r"-r requirements-torch\.lock --index-url https://download\.pytorch\.org/whl/cpu")
PINNED_IMAGE = re.compile(r"\S+:[\w.-]+@sha256:[0-9a-f]{64}")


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

    lines = [line.strip() for line in _read(root, f"{MODULE}/requirements-torch.lock").splitlines()]
    if "--only-binary :all:" not in lines:
        found.append("torch lock: source archives are not excluded")
    entries = [line for line in lines if line and not line.startswith("#") and line != "--only-binary :all:"]
    if len(entries) != 1 or not re.fullmatch(r"torch==2\.16\.0\+cpu(\s+--hash=sha256:[0-9a-f]{64})+", entries[0]):
        found.append("torch lock: not exactly torch==2.16.0+cpu with SHA-256 hashes")

    for path in sorted(glob.glob(os.path.join(root, ".github/workflows/*.y*ml"))):
        where = os.path.basename(path)
        workflow = yaml.safe_load(_read(root, path))
        if workflow.get("permissions") != {"contents": "read"}:
            found.append(f"{where}: top-level permissions are not exactly contents: read")
        if "pull_request_target" in str(workflow.get(True)):      # YAML reads the key "on" as True
            found.append(f"{where}: pull_request_target gives foreign code the rights of the base branch")
        for job_name, job in workflow["jobs"].items():
            if "container" in job or "services" in job:
                found.append(f"{where}: job {job_name} uses a container image")
            if "permissions" in job:
                found.append(f"{where}: job {job_name} sets its own permissions")
            for step in [job, *job.get("steps", [])]:
                if "uses" in step and step["uses"] not in ACTIONS:
                    found.append(f"{where}: action is not one of the reviewed commits: {step['uses']}")
                found += _install_problems(where, step.get("run", ""))

    for path in DOCKERFILES:
        text = _read(root, path)
        final_stage = re.split(r"(?im)^\s*FROM\s", text)[-1]
        users = re.findall(r"(?im)^\s*USER\s+(\S+)", final_stage)
        if not users or not all(re.fullmatch(r"[1-9]\d*(:[1-9]\d*)?", user) for user in users):
            found.append(f"{path}: the final stage does not run as a numeric user other than root")
        found += _install_problems(path, text)
        stages = set()
        for image, alias in re.findall(r"(?im)^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:[ \t]+AS[ \t]+(\S+))?", text):
            if image.lower() not in stages | {"scratch"} and not PINNED_IMAGE.fullmatch(image):
                found.append(f"{path}: base image is not pinned by digest: {image}")
            stages.add(alias.lower())

    if glob.glob(os.path.join(root, "*.dockerignore")):     # BuildKit prefers <Dockerfile>.dockerignore
        found.append("a second ignore file replaces .dockerignore")
    ignored = [line.strip() for line in _read(root, ".dockerignore").splitlines()]
    if not {".git", "**/.git"} & set(ignored):
        found.append(".dockerignore: pattern is missing: .git")
    found += [f".dockerignore: pattern is missing: {p}" for p in SECRET_PATTERNS if p not in ignored]
    found += [f".dockerignore: exception re-includes files: {line}" for line in ignored if line.startswith("!")]
    return found


# (file, pattern, replacement): each one must be reported. Without a pattern the file is created.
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
    "torch not from its lock": (WORKFLOW, r"-r requirements-torch\.lock", "torch==2.15.0"),
    "torch from the pip cache": (WORKFLOW, r"--no-cache-dir ", ""),
    "torch install without --require-hashes": (WORKFLOW, r"--require-hashes (?=--no-deps -r requirements-torch)", ""),
    "torch lock without hash": (f"{MODULE}/requirements-torch.lock", r"(?m)^(torch==\S+).*\n(    --hash.*\n)+", r"\1\n"),
    "torch lock with other version": (f"{MODULE}/requirements-torch.lock", r"(?m)^torch==2\.16\.0", "torch==2.15.0"),
    "torch lock allows source archives": (f"{MODULE}/requirements-torch.lock", r"(?m)^--only-binary :all:$", ""),
    **{f"{stage} FROM without digest in {path}": (path, pattern, r"\1") for path in DOCKERFILES
       for stage, pattern in (("first", r"(?m)^(FROM \S+?)@sha256:[0-9a-f]{64}"),
                              ("last", r"(?s)\A(.*\nFROM \S+?)@sha256:[0-9a-f]{64}"))},
    "other action commit": (WORKFLOW, r"actions/checkout@[0-9a-f]{40}", "actions/checkout@" + "0" * 40),
    "pull_request_target": (WORKFLOW, r"(?m)^  pull_request:", "  pull_request_target:"),
    "job container": (WORKFLOW, r"(?m)^  unit-tests:\n", "  unit-tests:\n    container: python:3.11\n"),
    "job services": (WORKFLOW, r"(?m)^  unit-tests:\n", "  unit-tests:\n    services: {db: {image: postgres}}\n"),
    "second ignore file": ("Dockerfile.dockerignore", None, ""),
    "no .git in .dockerignore": (".dockerignore", r"(?m)^\.git$", ""),
    "package missing from lock": (f"{MODULE}/requirements.lock", r"(?m)^numpy==.*\\\n(    --hash.*\n)+", ""),
    **{f"{kind} in {path}": (path, r"(?m)^USER .*$", new) for path in DOCKERFILES
       for kind, new in (("no USER", ""), ("USER root", "USER root"), ("USER 0", "USER 0"))},
    **{f"no {p} in .dockerignore": (".dockerignore", rf"(?m)^{re.escape(p)}$", "") for p in SECRET_PATTERNS},
}


class TestSupplyChain(unittest.TestCase):
    def test_t_sc_01_repository_files(self):
        self.assertEqual(violations(REPO), [])

    def test_t_sc_01_each_weakening_is_reported(self):
        files = [WORKFLOW, ".dockerignore", f"{MODULE}/requirements.lock", f"{MODULE}/requirements.txt",
                 f"{MODULE}/requirements-torch.lock", *DOCKERFILES]
        for label, (path, pattern, new) in MUTANTS.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as root:
                for name in files:
                    os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                    shutil.copy(os.path.join(REPO, name), os.path.join(root, name))
                text = new
                if pattern is not None:
                    with open(os.path.join(root, path), encoding="utf-8") as stream:
                        text, count = re.subn(pattern, new, stream.read(), count=1)
                    self.assertEqual(count, 1, "the mutation did not apply")
                with open(os.path.join(root, path), "w", encoding="utf-8") as stream:
                    stream.write(text)
                self.assertNotEqual(violations(root), [])


class TestRootImage(unittest.TestCase):
    """Image gốc: chỉ đọc Dockerfile và .dockerignore. Image CHƯA từng được build."""

    def setUp(self):
        self.final = re.split(r"(?im)^FROM\s.*$", _read(REPO, "Dockerfile"))
        self.patterns = [line.strip() for line in _read(REPO, ".dockerignore").splitlines()
                         if line.strip() and not line.startswith("#")]

    def test_models_archives_keys_and_tests_are_not_in_the_context(self):
        paths = [f"{MODULE}/{name}" for name in ("a.pt", "a.pth", "a.joblib", "a.npz", "a.tar.gz", "a.zip", "src/a.der",
                                                 "keystore/a", "msp/a", "wallets/a", "tests/test_x.py")]
        paths += ["a.pt"]
        self.assertEqual([p for p in paths if not _excluded(p, self.patterns)], [])

    def test_final_stage_copies_only_runtime_files_and_the_context_keeps_them(self):
        self.assertEqual(len(self.final), 3, "expected two stages")
        copies = [line.split()[1:] for line in self.final[-1].splitlines() if line.startswith("COPY ")]
        sources = [s for words in copies for s in words[:-1] if not s.startswith(("--", "/"))]
        self.assertEqual(sorted(sources), ["dataset", *(f"{MODULE}/{n}" for n in
                                                        ("configs", "main.py", "predict.py", "src"))])
        needed = [f"{MODULE}/requirements.lock", f"{MODULE}/requirements-torch.lock"]
        for source in sources:
            path = os.path.join(REPO, source)
            files = [path] if os.path.isfile(path) else glob.glob(os.path.join(path, "**", "*"), recursive=True)
            needed += [os.path.relpath(f, REPO).replace(os.sep, "/") for f in files
                       if os.path.isfile(f) and "__pycache__" not in f]
        self.assertIn("dataset/generate_dataset.py", needed)
        self.assertEqual([p for p in needed if _excluded(p, self.patterns)], [])

    def test_layout_and_private_data_folder(self):
        final = self.final[-1]
        self.assertIn(f"\nWORKDIR /app/{MODULE}\n", final)
        self.assertIn("\nCOPY dataset /app/dataset\n", final)
        self.assertIn("\nCOPY --from=build /opt/venv /opt/venv\n", final)
        self.assertIn("\nENV PATH=/opt/venv/bin:$PATH\n", final)
        self.assertIn(" fonts-dejavu-core ", final)
        config = yaml.safe_load(_read(REPO, f"{MODULE}/configs/config.yaml"))
        results = posixpath.normpath(f"/app/{MODULE}/{config['results_dir']}")
        processed = posixpath.dirname(posixpath.normpath(f"/app/{MODULE}/{config['data']['processed_npz']}"))
        made = re.search(r"(?m)^RUN install -d -o 10001 -g 10001 -m 0700 (.+)$", final)
        self.assertIsNotNone(made, "the data folders are not prepared")
        self.assertEqual(set(made.group(1).split()),
                         {"/electoral-local", "/electoral-local/secrets", results, processed})


if __name__ == "__main__":
    unittest.main()
