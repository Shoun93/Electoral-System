"""
A02 — Kho mở cam kết (A-AC-27).

Mỗi run có một file dữ liệu mã hóa bằng khóa dữ liệu riêng (DEK) và một bản ghi khóa để ở thư mục khác:
  <BALLOT_SECRETS_DIR>/<run_id>/ballot_salts_SECRET_LOCAL_ONLY.enc   {schema_version, run_id, entries}
  <BALLOT_SECRETS_DIR>/keys/<run_id>.dek.json                        {schema_version, run_id, kek_id, wrapped_dek}
DEK được bọc bằng BALLOT_SALT_KEY, hoặc bằng khóa công khai của bên giữ khóa sau khi bàn giao.

Giới hạn:
  - Chỉ cho dữ liệu giả lập. Căn cứ pháp lý để mở phiếu thật chưa có [Legal confirmation needed].
  - Quy tắc hai người dựa trên mã người vận hành tự khai, không chứng minh có hai người khác nhau. Riêng biên bản
    đổi khóa có hai chữ ký.
  - read_store() là hàm nội bộ: gọi thẳng thì không qua nhật ký và quy tắc hai người.
  - Nhật ký nối chuỗi băm phát hiện sửa hoặc xóa ở giữa; không phát hiện xóa đuôi hay viết lại toàn bộ.
  - Xóa file không bảo đảm dữ liệu biến mất khỏi ổ đĩa hoặc khỏi bản sao mà người gọi không khai.
  - Nhật ký thuộc về một BALLOT_SECRETS_DIR. Bản ghi khóa tạo ra khi dùng thư mục khác, hoặc còn nằm ở nơi khác mà hai
    người khai là đã hủy, thì erase() không biết. Hai chữ ký chứng minh biên bản không bị sửa, không chứng minh danh tính.
  - Máy tắt đột ngột có thể để lại *.tmp.* trong BALLOT_SECRETS_DIR, hoặc kho của một run chưa có manifest.json.
    Các file đó phải kiểm và hủy bằng tay.
"""
import base64
import collections
import contextlib
import datetime
import hashlib
import json
import os
import re

from cryptography.exceptions import InvalidSignature
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

import commitment as cm
import merkle
import privacy
import secrets_store as sec
from hashchain import HashChain
from manifest import file_sha256

SCHEMA_VERSION = "1"
DATA_NAME = "ballot_salts_SECRET_LOCAL_ONLY.enc"
ENTRY_FIELDS = {"pseudo_id", "salt", "pred", "conf", "image_sha256"}
REASON_CODES = frozenset({"SYNTHETIC_AUDIT_VERIFICATION", "SYNTHETIC_REPRODUCIBILITY_CHECK",
                          "SYNTHETIC_DISPUTE_SIMULATION"})
CONF_RE = re.compile(r"0\.\d{4}|1\.0000", re.ASCII)
RUN_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
# Mã ngẫu nhiên do sổ hồ sơ cấp. Định dạng chặn tên và chữ tự do, không chặn được người cố ý nhét số giấy tờ vào.
CASE_REF_RE = re.compile(r"CASE-[0-9a-f]{32}")
VERIFIER_RE = re.compile(r"OP-[0-9a-f]{8}")
OAEP = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


class OpeningStoreError(RuntimeError):
    """Kho, bản ghi khóa hoặc nhật ký không hợp lệ."""


class OpeningRefused(OpeningStoreError):
    """Yêu cầu bị từ chối. Thông báo chỉ là mã cố định, không lặp lại giá trị người gọi đưa vào."""


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _json(data, error):
    """Lỗi được ném ngoài khối except: JSONDecodeError giữ nguyên bản rõ trong thuộc tính doc."""
    try:
        return json.loads(data)
    except ValueError:
        pass
    raise OpeningStoreError(error)


# --- Bọc và mở DEK: wrap(dek) -> (kek_id, bytes); unwrap(kek_id, bytes) -> dek -----------------------------------

def fernet_wrap(key):
    return lambda dek: (sec.key_fingerprint(key), Fernet(key).encrypt(dek))


def fernet_unwrap(key):
    return lambda kek_id, wrapped: Fernet(key).decrypt(wrapped) if kek_id == sec.key_fingerprint(key) else None


def _public_id(public_key):
    return sec.key_fingerprint(public_key.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo))


def _require_rsa(key, kind):
    if not isinstance(key, kind) or key.key_size < 2048:
        raise sec.SecretKeyError("Khóa bọc phải là khóa RSA từ 2048 bit.")


def public_wrap(public_key):
    """Nên dùng khóa từ 3072 bit."""
    _require_rsa(public_key, rsa.RSAPublicKey)
    return lambda dek: (_public_id(public_key), public_key.encrypt(dek, OAEP))


def private_unwrap(private_key):
    """Nên dùng khóa từ 3072 bit."""
    _require_rsa(private_key, rsa.RSAPrivateKey)
    return lambda kek_id, wrapped: (private_key.decrypt(wrapped, OAEP)
                                    if kek_id == _public_id(private_key.public_key()) else None)


# --- Ghi và đọc --------------------------------------------------------------------------------------------------

def store_paths(secrets_dir, run_id):
    """(file dữ liệu, bản ghi khóa)."""
    if not isinstance(run_id, str) or not RUN_ID_RE.fullmatch(run_id):
        raise OpeningStoreError("run_id không hợp lệ")
    return (sec.assert_outside_git_worktree(os.path.join(secrets_dir, run_id, DATA_NAME)),
            sec.assert_outside_git_worktree(os.path.join(secrets_dir, "keys", run_id + ".dek.json")))


def _check_payload(payload, run_id):
    """Trả về entries. Thông báo lỗi không chứa giá trị nào của bản ghi."""
    if not isinstance(payload, dict) or set(payload) != {"schema_version", "run_id", "entries"}:
        raise OpeningStoreError("kho phải có đúng các trường schema_version, run_id, entries")
    if payload["schema_version"] != SCHEMA_VERSION or payload["run_id"] != run_id:
        raise OpeningStoreError("schema_version hoặc run_id của kho không khớp")
    entries = payload["entries"]
    if not isinstance(entries, list) or not entries:
        raise OpeningStoreError("entries phải là danh sách không rỗng")
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != ENTRY_FIELDS:
            raise OpeningStoreError("một entry thiếu trường hoặc có trường lạ")
        try:
            cm.validate_hex("pseudo_id", entry["pseudo_id"], cm.PSEUDO_ID_SIZE)
            cm.validate_hex("salt", entry["salt"], cm.SALT_SIZE)
            cm.validate_hex("image_sha256", entry["image_sha256"], cm.SHA256_SIZE)
            valid = entry["pred"] in cm.VALID_PREDS and CONF_RE.fullmatch(entry["conf"])
        except (ValueError, TypeError):
            valid = False
        if not valid:
            raise OpeningStoreError("một entry có giá trị sai định dạng")
    if len({entry["pseudo_id"] for entry in entries}) != len(entries):
        raise OpeningStoreError("pseudo_id trùng trong kho")
    return entries


def _key_record(run_id, dek, wrap):
    kek_id, wrapped = wrap(dek)
    return _canonical({"schema_version": SCHEMA_VERSION, "run_id": run_id, "kek_id": kek_id,
                       "wrapped_dek": base64.b64encode(wrapped).decode("ascii")})


def write_store(entries, run_id, secrets_dir):
    """Ghi kho của một run theo thứ tự ngẫu nhiên riêng. Trả về SHA-256 của bản mã để đưa vào manifest.

    Không ghi đè: FileExistsError nếu run đã có kho hoặc bản ghi khóa."""
    data_path, record_path = store_paths(secrets_dir, run_id)
    wrap = fernet_wrap(sec.require_env_key())
    payload = {"schema_version": SCHEMA_VERSION, "run_id": run_id, "entries": privacy.shuffled(entries)}
    _check_payload(payload, run_id)
    dek = Fernet.generate_key()
    token = Fernet(dek).encrypt(_canonical(payload))
    if os.path.lexists(data_path):                       # trước khi tạo bản ghi khóa, để không sót khóa thừa
        raise FileExistsError(data_path)
    sec._atomic_write_restricted(record_path, _key_record(run_id, dek, wrap))
    try:
        sec._atomic_write_restricted(data_path, token)
    except BaseException:
        # Lỗi có thể đến sau khi file dữ liệu đã nằm đúng chỗ: khi đó đây là khóa duy nhất mở được nó.
        if not os.path.lexists(data_path):
            with contextlib.suppress(OSError):           # lỗi đầu tiên mới là lỗi cần báo
                os.unlink(record_path)                   # chỉ tới đây khi chính lần gọi này đã tạo bản ghi
        raise
    return hashlib.sha256(token).hexdigest()


def _read_dek(record_path, run_id, unwrap):
    record = None
    if os.path.isfile(record_path):
        with open(record_path, "rb") as f:
            record = _json(f.read(), "bản ghi khóa không phải JSON")
    if not isinstance(record, dict) or set(record) != {"schema_version", "run_id", "kek_id", "wrapped_dek"} \
            or record["schema_version"] != SCHEMA_VERSION or record["run_id"] != run_id:
        raise sec.SecretKeyError("Thiếu bản ghi khóa, hoặc bản ghi khóa không thuộc run này.")
    try:
        dek = unwrap(record["kek_id"], base64.b64decode(record["wrapped_dek"], validate=True))
    except (InvalidToken, ValueError, TypeError):
        dek = None
    if dek is None:
        raise sec.SecretKeyError("Không mở được khóa dữ liệu: sai khóa hoặc bản ghi khóa đã hỏng.")
    return dek


def read_store(data_path, record_path, run_id, unwrap=None):
    """Giải mã và kiểm tra kho, chỉ trong bộ nhớ. unwrap mặc định dùng BALLOT_SALT_KEY."""
    dek = _read_dek(record_path, run_id, unwrap or fernet_unwrap(sec.require_env_key()))
    with open(data_path, "rb") as f:
        token = f.read()
    try:
        plain = Fernet(dek).decrypt(token)
    except (InvalidToken, ValueError):
        plain = None
    if plain is None:
        raise sec.SecretKeyError("Giải mã kho thất bại: sai khóa hoặc bản mã đã bị sửa.")
    return _check_payload(_json(plain, "nội dung kho không phải JSON"), run_id)


# --- Nhật ký: mỗi sự kiện một file, tạo độc quyền nên hai tiến trình không ghi đè nhau -----------------------------

def _log_names(log_dir):
    return sorted(n for n in os.listdir(log_dir) if re.fullmatch(r"[0-9]{8}\.json", n))


def log_event(log_dir, entry):
    sec.ensure_private_dir(sec.assert_outside_git_worktree(log_dir))
    while True:
        names = _log_names(log_dir)
        seq = int(names[-1][:-5]) + 1 if names else 0
        prev = file_sha256(os.path.join(log_dir, names[-1])) if names else "0" * 64
        try:
            sec._atomic_write_restricted(os.path.join(log_dir, f"{seq:08d}.json"),
                                         _canonical({"entry": entry, "prev_sha256": prev}))
            return
        except FileExistsError:                          # tiến trình khác vừa ghi số này
            continue


def read_log(log_dir):
    """Danh sách entry. OpeningStoreError nếu có sự kiện bị sửa hoặc bị xóa ở giữa."""
    entries, prev = [], "0" * 64
    for name in _log_names(log_dir) if os.path.isdir(log_dir) else []:
        with open(os.path.join(log_dir, name), "rb") as f:
            data = f.read()
        event = _json(data, f"nhật ký {name} không phải JSON")
        if event.get("prev_sha256") != prev:
            raise OpeningStoreError(f"nhật ký bị đứt chuỗi tại {name}")
        entries.append(event["entry"])
        prev = hashlib.sha256(data).hexdigest()
    return entries


def _signed_by_two(event):
    """Biên bản đổi khóa có hai chữ ký hợp lệ của hai khóa khác nhau."""
    statement = _canonical({k: v for k, v in event.items() if k != "signatures"})
    keys = set()
    try:
        for s in event["signatures"].values():
            key = bytes.fromhex(s["public_key"])
            Ed25519PublicKey.from_public_bytes(key).verify(bytes.fromhex(s["signature"]), statement)
            keys.add(key)
    except (InvalidSignature, ValueError, KeyError, TypeError, AttributeError):
        return False
    return len(keys) == 2


def _path_id(path):
    """Nhật ký cần nhận ra đường dẫn cũ, không cần chứa nó."""
    return hashlib.sha256(os.fsencode(path)).hexdigest()


def _difference(left, right):
    left, right = collections.Counter(left), collections.Counter(right)
    return sorted(((left - right) + (right - left)).elements())


class OpeningStore:
    """Kho của một run hoàn tất. unwrap và record_path chỉ cần khi khóa đã được bàn giao."""

    def __init__(self, run_dir, secrets_dir, *, data_path=None, record_path=None, unwrap=None):
        with open(os.path.join(run_dir, "manifest.json"), encoding="utf-8") as f:
            self.manifest = json.load(f)
        self.run_dir, self.run_id = run_dir, self.manifest["run_id"]
        default_data, default_record = store_paths(secrets_dir, self.run_id)
        self.data_path = sec.assert_outside_git_worktree(data_path or default_data)
        self.record_path = sec.assert_outside_git_worktree(record_path or default_record)
        self.default_data, self.keys_dir = default_data, os.path.dirname(default_record)
        self.log_dir = os.path.join(secrets_dir, "custodian_log")
        self.unwrap = unwrap

    def _log(self, **entry):
        log_event(self.log_dir, dict(entry, time=_now().isoformat()))

    def _refuse(self, code):
        self._log(event="REFUSED", code=code)
        raise OpeningRefused(code)

    def _two_people(self, verifiers):
        if not isinstance(verifiers, (list, tuple)) or len(verifiers) != 2 or verifiers[0] == verifiers[1] \
                or not all(isinstance(v, str) and VERIFIER_RE.fullmatch(v) for v in verifiers):
            self._refuse("TWO_VERIFIERS_REQUIRED")
        return list(verifiers)

    def _authorise(self, reason_code, case_ref, verifiers):
        if self.manifest.get("data_origin") != privacy.SYNTHETIC_ORIGIN:
            self._refuse("NOT_SYNTHETIC_DATA")
        if reason_code not in REASON_CODES:
            self._refuse("REASON_CODE_NOT_ALLOWED")
        if not isinstance(case_ref, str) or not CASE_REF_RE.fullmatch(case_ref):
            self._refuse("CASE_REF_NOT_VALID")
        return {"reason_code": reason_code, "case_ref": case_ref, "verifier": self._two_people(verifiers)}

    @contextlib.contextmanager
    def _reading(self):
        """Mọi lần đọc khóa hoặc kho mà thất bại đều được ghi nhật ký."""
        try:
            yield
        except Exception:
            self._log(event="REFUSED", code="STORE_NOT_READABLE")
            raise

    def _entries(self):
        """{commitment tính lại: entry}."""
        entries = read_store(self.data_path, self.record_path, self.run_id, self.unwrap)
        by_commit = {cm.commit_hash(bytes.fromhex(e["salt"]), e["pseudo_id"], e["pred"], float(e["conf"]),
                                    e["image_sha256"]): e for e in entries}
        if len(by_commit) != len(entries):
            raise OpeningStoreError("hai entry có cùng commitment")
        return by_commit

    def _check(self, ledger_commits):
        commits = sorted(self._entries())
        chain_path = os.path.join(self.run_dir, "hashchain.json")
        with open(os.path.join(self.run_dir, "fabric_batch.json"), encoding="utf-8") as f:
            batch = json.load(f)
        chain = HashChain.load(chain_path, check=False)        # CHAIN_VERIFY phải báo được chuỗi hỏng
        in_chain = [b.data["commit"] for b in chain.blocks if b.data.get("type") == "ballot_commitment"]
        root = merkle.root(commits)
        root_ok = batch["batch_id"].endswith("-" + root[:16]) and batch.get("expected_root_local_only") == root
        ledger = collections.Counter(ledger_commits)
        repeated = {c for c, n in ledger.items() if n > 1}
        checks = {
            "STORE_DIGEST": file_sha256(self.data_path) == self.manifest.get("opening_store_sha256"),
            "CHAIN_DIGEST": file_sha256(chain_path) == self.manifest["artifacts"].get("hashchain.json"),
            "CHAIN_VERIFY": chain.verify(),
            "CHAIN_COMMITMENTS": _difference(in_chain, commits),
            "MERKLE_ROOT": root_ok,
            "BATCH_REFS": _difference(batch["refs"], commits) or batch["refs"] == commits,   # False: sai thứ tự
            "LEDGER": sorted((set(commits) - set(ledger)) | repeated),           # sổ cái được có phiếu của lô khác
        }
        checks = {code: {"ok": result, "mismatches": int(not result), "commitments": []} if isinstance(result, bool)
                  else {"ok": not result, "mismatches": len(result), "commitments": result}
                  for code, result in checks.items()}
        return {"run_id": self.run_id, "ok": all(c["ok"] for c in checks.values()), "checks": checks,
                "counts": {"entries": len(commits), "batch_refs": len(batch["refs"]), "chain": len(in_chain),
                           "ledger_other": len(set(ledger) - set(commits))}}

    def verify(self, ledger_commits, *, reason_code, case_ref, verifiers):
        """Đối chiếu toàn bộ. Báo cáo chỉ có số đếm, đúng/sai và commitment.

        ledger_commits: các commitment có trên sổ cái. Dùng bản xuất cục bộ thì chỉ chứng minh hồ sơ của người vận
        hành nhất quán với nhau."""
        request = self._authorise(reason_code, case_ref, verifiers)
        with self._reading():
            report = self._check(ledger_commits)
        self._log(event="BULK_VERIFICATION", run_id=self.run_id, ok=report["ok"], **request)
        return report

    def open_ballot(self, commit, *, reason_code, case_ref, verifiers):
        """Mở một phiếu theo commitment: chỉ trả pred và conf, sau khi đã ghi nhật ký."""
        request = self._authorise(reason_code, case_ref, verifiers)
        with self._reading():
            digest = file_sha256(self.data_path)
        if digest != self.manifest.get("opening_store_sha256"):
            self._refuse("STORE_DIGEST")
        with self._reading():
            entries = self._entries()
        entry = entries.get(commit) if isinstance(commit, str) else None
        if entry is None:
            self._refuse("COMMITMENT_NOT_IN_STORE")
        self._log(commit=commit, **request)
        return {"commit": commit, "pred": entry["pred"], "conf": entry["conf"]}

    def rewrap(self, wrap, new_record_path, signers, *, reason_code, case_ref):
        """Đổi khóa bọc: ghi biên bản hai chữ ký rồi mới ghi bản ghi khóa mới. File dữ liệu và manifest không đổi.

        signers: {mã người vận hành: khóa riêng Ed25519}, đúng hai người với hai khóa khác nhau."""
        request = self._authorise(reason_code, case_ref, list(signers))
        public = {who: key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
                  for who, key in signers.items()}
        if len(set(public.values())) != 2:
            self._refuse("TWO_VERIFIERS_REQUIRED")
        new_record_path = sec.assert_outside_git_worktree(new_record_path)
        run_dir = os.path.realpath(self.run_dir)
        if os.path.commonpath([run_dir, new_record_path]) == run_dir \
                or os.path.dirname(new_record_path) == os.path.dirname(self.data_path):
            self._refuse("KEY_RECORD_LOCATION")
        if os.path.lexists(new_record_path):
            raise FileExistsError(new_record_path)
        with self._reading():
            dek = _read_dek(self.record_path, self.run_id, self.unwrap or fernet_unwrap(sec.require_env_key()))
        record = _key_record(self.run_id, dek, wrap)
        digest = hashlib.sha256(record).hexdigest()
        sec.ensure_private_dir(os.path.dirname(new_record_path))      # từ chối trước khi ký và ghi biên bản
        statement = {"event": "KEY_REWRAPPED", "run_id": self.run_id, "time": _now().isoformat(),
                     "old_key_record_sha256": file_sha256(self.record_path), "new_key_record_sha256": digest, **request}
        log_event(self.log_dir, dict(statement, signatures={
            who: {"public_key": public[who], "signature": key.sign(_canonical(statement)).hex()}
            for who, key in signers.items()}))
        try:
            sec._atomic_write_restricted(new_record_path, record)
        except BaseException:
            if not os.path.lexists(new_record_path):
                self._log(event="KEY_RECORD_NOT_WRITTEN", run_id=self.run_id, sha256=[digest])
            raise

    def _events(self):
        return [e for e in read_log(self.log_dir) if e.get("run_id") == self.run_id]

    def _live_key_records(self):
        """SHA-256 của mọi bản ghi khóa mở được run này: bản đang dùng và các bản trong nhật ký, trừ bản đã hủy."""
        live, gone = {file_sha256(self.record_path)} if os.path.isfile(self.record_path) else set(), set()
        for e in self._events():
            if e.get("event") == "KEY_REWRAPPED":
                live |= {e["old_key_record_sha256"], e["new_key_record_sha256"]}
            elif e.get("event") in ("KEY_RECORD_DESTROYED", "KEY_RECORD_NOT_WRITTEN"):
                gone |= set(e["sha256"])
        return live - gone

    def _default_files(self):
        """{đường dẫn: SHA-256} của các file nằm ở chỗ mặc định, dù kho này được mở bằng bản sao ở chỗ khác."""
        keys = os.listdir(self.keys_dir) if os.path.isdir(self.keys_dir) else []
        paths = [self.default_data, *(os.path.join(self.keys_dir, name) for name in keys)]
        return {os.path.realpath(p): file_sha256(p) for p in paths if os.path.isfile(p)}

    def _interrupted(self, action, target=None):
        """Lần hủy đã bắt đầu mà chưa xong, hoặc None. target: chỉ xét những lần có đường dẫn này."""
        found = None
        for e in self._events():
            if e.get("event") in (action, action + "_STARTED") and (target is None or _path_id(target) in e["targets"]):
                found = None if e["event"] == action else e
        return found

    def _destroy(self, action, paths, digests, interrupted, **fields):
        """Ghi ý định, xóa, ghi hoàn tất. Gọi lại sau khi bị ngắt thì xóa nốt, và phải khai đủ như lần đầu."""
        targets = {_path_id(p): p for p in paths}
        before = set(interrupted["targets"]) if interrupted else set()
        if not before <= set(targets):
            self._refuse("ALL_COPIES_OF_THE_FIRST_CALL_REQUIRED")
        for target, path in targets.items():
            if not os.path.lexists(path):
                if target not in before:                 # có thể là gõ sai: một bản sao vẫn còn đâu đó
                    self._refuse("COPY_NOT_FOUND")
            elif not os.path.isfile(path) or file_sha256(path) not in digests:
                self._refuse("NOT_A_COPY")
        if any(digest in digests and path not in paths for path, digest in self._default_files().items()):
            self._refuse("UNDECLARED_COPY")
        fields = dict(fields, run_id=self.run_id, sha256=sorted(digests), targets=sorted(targets))
        self._log(event=action + "_STARTED", **fields)
        for path in paths:
            if os.path.lexists(path):
                os.unlink(path)
        self._log(event=action, **fields)

    def retire_key_record(self, new_store, copies, ledger_commits, *, reason_code, case_ref, verifiers):
        """Hủy mọi bản sao của bản ghi khóa đang dùng, chỉ sau khi new_store (bản ghi khóa mới của chính run này, có
        biên bản đổi khóa) qua toàn bộ đối chiếu."""
        request = self._authorise(reason_code, case_ref, verifiers)
        if new_store.manifest != self.manifest:
            self._refuse("NOT_THE_SAME_RUN")
        try:
            verified = new_store._check(ledger_commits)["ok"]
        except Exception:
            verified = False
        if not verified:
            self._log(event="INCIDENT", code="NEW_KEY_RECORD_NOT_VERIFIED", run_id=self.run_id)
            raise OpeningRefused("NEW_KEY_RECORD_NOT_VERIFIED")
        interrupted = self._interrupted("KEY_RECORD_DESTROYED", self.record_path)
        if interrupted:
            old = set(interrupted["sha256"])
        elif os.path.isfile(self.record_path):
            old = {file_sha256(self.record_path)}
        else:
            self._refuse("COPY_NOT_FOUND")
        new = file_sha256(new_store.record_path)
        if not any(e.get("event") == "KEY_REWRAPPED" and {e["old_key_record_sha256"]} == old
                   and e["new_key_record_sha256"] == new and _signed_by_two(e) for e in self._events()):
            self._refuse("NO_SIGNED_REWRAP")
        self._destroy("KEY_RECORD_DESTROYED", sorted({self.record_path, *map(os.path.realpath, copies)}), old,
                      interrupted, **request)

    def erase(self, key_copies, data_copies, *, retention_until, reason_code, case_ref, verifiers, declared_destroyed=()):
        """Hủy khóa của một run rồi xóa file dữ liệu; hash chain và manifest giữ nguyên.

        key_copies phải có mọi bản ghi khóa còn sống, kể cả bản do rewrap() tạo ra.
        retention_until: thời điểm hết hạn lưu. None nghĩa là chưa có quy định (PD-32) nên bị từ chối.
        declared_destroyed: SHA-256 của bản ghi khóa có trong nhật ký mà hai người xác nhận không còn tồn tại."""
        request = self._authorise(reason_code, case_ref, verifiers)
        if retention_until is None or _now() < retention_until:
            self._refuse("RETENTION_NOT_ENDED")
        keys = sorted({self.record_path, *map(os.path.realpath, key_copies)})
        data = sorted({self.data_path, *map(os.path.realpath, data_copies)})
        interrupted = self._interrupted("RUN_ERASED")
        known, declared = self._live_key_records(), set(declared_destroyed)
        if not declared <= known:
            self._refuse("NOT_A_KNOWN_KEY_RECORD")
        present = {file_sha256(p) for p in keys if os.path.isfile(p)}
        if declared & (present | set(self._default_files().values())):
            self._refuse("KEY_RECORD_STILL_EXISTS")
        before = set(interrupted["sha256"]) if interrupted else set()
        live = known - declared
        if not live <= present | before:
            self._refuse("ANOTHER_KEY_RECORD_EXISTS")
        # Khóa trước: dừng giữa chừng thì bản mã cũng không mở được.
        self._destroy("RUN_ERASED", [*keys, *(p for p in data if p not in keys)],
                      live | before | {self.manifest["opening_store_sha256"]}, interrupted,
                      declared_destroyed=sorted(declared), **request)
