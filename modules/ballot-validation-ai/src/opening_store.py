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
  - Nhật ký nối chuỗi băm phát hiện sửa hoặc xóa ở giữa; không phát hiện xóa đuôi hay viết lại toàn bộ.
  - Xóa file không bảo đảm dữ liệu biến mất khỏi ổ đĩa hoặc khỏi bản sao mà người gọi không khai.
"""
import base64
import collections
import datetime
import hashlib
import json
import os
import re

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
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
# Mã ngẫu nhiên do sổ hồ sơ cấp: 32 hex nên không chứa được tên người hay số giấy tờ.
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


def public_wrap(public_key):
    return lambda dek: (_public_id(public_key), public_key.encrypt(dek, OAEP))


def private_unwrap(private_key):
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


def _write_key_record(path, run_id, dek, wrap):
    kek_id, wrapped = wrap(dek)
    record = {"schema_version": SCHEMA_VERSION, "run_id": run_id, "kek_id": kek_id,
              "wrapped_dek": base64.b64encode(wrapped).decode("ascii")}
    sec._atomic_write_restricted(path, _canonical(record))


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
    _write_key_record(record_path, run_id, dek, wrap)
    sec._atomic_write_restricted(data_path, token)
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
    return sorted(n for n in os.listdir(log_dir) if n.endswith(".json"))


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
    for seq, name in enumerate(_log_names(log_dir) if os.path.isdir(log_dir) else []):
        with open(os.path.join(log_dir, name), "rb") as f:
            data = f.read()
        event = _json(data, f"nhật ký {name} không phải JSON")
        if name != f"{seq:08d}.json" or event.get("prev_sha256") != prev:
            raise OpeningStoreError(f"nhật ký bị đứt chuỗi tại {name}")
        entries.append(event["entry"])
        prev = hashlib.sha256(data).hexdigest()
    return entries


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

    def _entries(self):
        """{commitment tính lại: entry}. Lần đọc thất bại cũng được ghi nhật ký."""
        try:
            entries = read_store(self.data_path, self.record_path, self.run_id, self.unwrap)
        except (sec.SecretHandlingError, OpeningStoreError, OSError):
            self._log(event="REFUSED", code="STORE_NOT_READABLE")
            raise
        return {cm.commit_hash(bytes.fromhex(e["salt"]), e["pseudo_id"], e["pred"], float(e["conf"]),
                               e["image_sha256"]): e for e in entries}

    def _check(self, ledger_commits):
        commits = sorted(self._entries())
        chain_path = os.path.join(self.run_dir, "hashchain.json")
        with open(os.path.join(self.run_dir, "fabric_batch.json"), encoding="utf-8") as f:
            batch = json.load(f)
        chain = HashChain.load(chain_path)
        in_chain = [b.data["commit"] for b in chain.blocks if b.data.get("type") == "ballot_commitment"]
        root = merkle.root(commits)
        root_ok = batch["batch_id"].endswith("-" + root[:16]) and batch.get("expected_root_local_only", root) == root
        checks = {
            "STORE_DIGEST": file_sha256(self.data_path) == self.manifest.get("opening_store_sha256"),
            "CHAIN_DIGEST": file_sha256(chain_path) == self.manifest["artifacts"].get("hashchain.json"),
            "CHAIN_VERIFY": chain.verify(),
            "CHAIN_COMMITMENTS": _difference(in_chain, commits),
            "MERKLE_ROOT": root_ok,
            "BATCH_REFS": _difference(batch["refs"], commits),
            "LEDGER": sorted(set(commits) - set(ledger_commits)),
        }
        checks = {code: {"ok": result, "mismatches": int(not result), "commitments": []} if isinstance(result, bool)
                  else {"ok": not result, "mismatches": len(result), "commitments": result}
                  for code, result in checks.items()}
        return {"run_id": self.run_id, "ok": all(c["ok"] for c in checks.values()), "checks": checks,
                "counts": {"entries": len(commits), "batch_refs": len(batch["refs"]), "chain": len(in_chain)}}

    def verify(self, ledger_commits, *, reason_code, case_ref, verifiers):
        """Đối chiếu toàn bộ. Báo cáo chỉ có số đếm, đúng/sai và commitment.

        ledger_commits: các commitment có trên sổ cái. Dùng bản xuất cục bộ thì chỉ chứng minh hồ sơ của người vận
        hành nhất quán với nhau."""
        request = self._authorise(reason_code, case_ref, verifiers)
        report = self._check(ledger_commits)
        self._log(event="BULK_VERIFICATION", run_id=self.run_id, ok=report["ok"], **request)
        return report

    def open_ballot(self, commit, *, reason_code, case_ref, verifiers):
        """Mở một phiếu theo commitment: chỉ trả pred và conf, sau khi đã ghi nhật ký."""
        request = self._authorise(reason_code, case_ref, verifiers)
        entries = self._entries()
        if file_sha256(self.data_path) != self.manifest.get("opening_store_sha256"):
            self._refuse("STORE_DIGEST")
        entry = entries.get(commit) if isinstance(commit, str) else None
        if entry is None:
            self._refuse("COMMITMENT_NOT_IN_STORE")
        self._log(commit=commit, **request)
        return {"commit": commit, "pred": entry["pred"], "conf": entry["conf"]}

    def rewrap(self, wrap, new_record_path, signers):
        """Đổi khóa bọc: ghi bản ghi khóa mới và biên bản hai chữ ký. File dữ liệu và manifest không đổi.

        signers: {mã người vận hành: khóa riêng Ed25519}, đúng hai người với hai khóa khác nhau."""
        self._two_people(list(signers))
        public = {who: key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
                  for who, key in signers.items()}
        if len(set(public.values())) != 2:
            self._refuse("TWO_VERIFIERS_REQUIRED")
        new_record_path = sec.assert_outside_git_worktree(new_record_path)
        dek = _read_dek(self.record_path, self.run_id, self.unwrap or fernet_unwrap(sec.require_env_key()))
        _write_key_record(new_record_path, self.run_id, dek, wrap)
        statement = {"event": "KEY_REWRAPPED", "run_id": self.run_id, "time": _now().isoformat(),
                     "old_key_record_sha256": file_sha256(self.record_path),
                     "new_key_record_sha256": file_sha256(new_record_path)}
        log_event(self.log_dir, dict(statement, signatures={
            who: {"public_key": public[who], "signature": key.sign(_canonical(statement)).hex()}
            for who, key in signers.items()}))

    def retire_key_record(self, new_store, copies, ledger_commits):
        """Hủy mọi bản sao của bản ghi khóa cũ, chỉ sau khi new_store (bản ghi khóa mới) qua toàn bộ đối chiếu."""
        old = file_sha256(self.record_path)
        try:
            verified = new_store.run_id == self.run_id and new_store._check(ledger_commits)["ok"]
        except (sec.SecretHandlingError, OpeningStoreError, OSError):
            verified = False
        if not verified:
            self._log(event="INCIDENT", code="NEW_KEY_RECORD_NOT_VERIFIED", run_id=self.run_id)
            raise OpeningRefused("NEW_KEY_RECORD_NOT_VERIFIED")
        copies = {os.path.realpath(p) for p in copies} | {self.record_path}
        if os.path.realpath(new_store.record_path) in copies or any(file_sha256(p) != old for p in copies):
            self._refuse("NOT_A_COPY_OF_THE_OLD_KEY_RECORD")
        for path in copies:
            os.unlink(path)
        self._log(event="KEY_RECORD_DESTROYED", run_id=self.run_id, key_record_sha256=old, copies=len(copies))

    def erase(self, key_copies, data_copies, *, retention_until, verifiers):
        """Hủy khóa của một run rồi xóa file dữ liệu; hash chain và manifest giữ nguyên.

        retention_until: thời điểm hết hạn lưu. None nghĩa là chưa có quy định (PD-32) nên bị từ chối."""
        verifiers = self._two_people(verifiers)
        if retention_until is None or _now() < retention_until:
            self._refuse("RETENTION_NOT_ENDED")
        keys = {os.path.realpath(p) for p in key_copies} | {self.record_path}
        data = {os.path.realpath(p) for p in data_copies} | {self.data_path}
        key_digest, data_digest = file_sha256(self.record_path), self.manifest["opening_store_sha256"]
        if any(file_sha256(p) != key_digest for p in keys) or any(file_sha256(p) != data_digest for p in data):
            self._refuse("NOT_A_COPY_OF_THIS_STORE")
        for path in [*keys, *data]:                      # khóa trước: dừng giữa chừng thì bản mã cũng không mở được
            os.unlink(path)
        self._log(event="RUN_ERASED", run_id=self.run_id, key_record_sha256=key_digest,
                  opening_store_sha256=data_digest, copies=len(keys) + len(data), verifier=verifiers)
