"""
PBFT (Practical Byzantine Fault Tolerance — Castro & Liskov, 1999) cục bộ bằng Python.

Mục đích: mô phỏng và kiểm chứng giao thức đồng thuận chịu lỗi Byzantine 3 pha
(PRE_PREPARE -> PREPARE -> COMMIT) kèm VIEW_CHANGE / NEW_VIEW cho cụm n >= 3f + 1 node
(mặc định n = 4, f = 1, quorum = 2f + 1).

LƯU Ý QUAN TRỌNG:
  * Đây là module mô phỏng PBFT trong một tiến trình (in-process), chỉ dùng thư viện
    chuẩn Python, để kiểm thử logic đồng thuận và toàn vẹn sổ cái cục bộ.
  * Đây KHÔNG phải triển khai mạng đa máy và KHÔNG phải SmartBFT của Hyperledger Fabric
    (cấu hình SmartBFT 4 orderer cho Fabric 3.1.5 nằm ở modules/blockchain-ledger/network/bft/).
  * PBFTBallotLedger tuân thủ A02: mỗi phiếu chỉ lưu cam kết hex chữ thường 64 ký tự
    (không lưu nhãn, độ tin cậy, hash ảnh, salt hay tên file).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import Any

_COMMIT_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_GENESIS_PREV_HASH = "0" * 64


class FaultMode(str, Enum):
    """Chế độ hoạt động/lỗi của một replica trong mô phỏng PBFT."""

    HONEST = "honest"
    CRASH = "crash"
    BYZANTINE_EQUIVOCATE = "byzantine_equivocate"
    BYZANTINE_TAMPER = "byzantine_tamper"
    BYZANTINE_FORGE_MAC = "byzantine_forge_mac"


class PBFTConsensusError(RuntimeError):
    """Ném ra khi cụm không đạt quorum 2f + 1 (fail-closed, không ghi block dở dang)."""


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _sha256_hex(obj: Any) -> str:
    return hashlib.sha256(_canonical_json(obj)).hexdigest()


def _message_mac_input(
    msg_type: str,
    view: int,
    seq: int,
    digest: str,
    sender: int,
    payload: dict[str, Any],
) -> bytes:
    return _canonical_json(
        {
            "msg_type": msg_type,
            "view": view,
            "seq": seq,
            "digest": digest,
            "sender": sender,
            "payload": payload,
        }
    )


def _compute_mac(key: bytes, msg_bytes: bytes) -> str:
    return hmac.new(key, msg_bytes, hashlib.sha256).hexdigest()


@dataclass
class PBFTMessage:
    """Thông điệp PBFT có MAC theo cặp (sender -> recipient)."""

    msg_type: str
    view: int
    seq: int
    digest: str
    sender: int
    payload: dict[str, Any] = field(default_factory=dict)
    authenticators: dict[int, str] = field(default_factory=dict)

    def body_bytes(self) -> bytes:
        return _message_mac_input(
            self.msg_type,
            self.view,
            self.seq,
            self.digest,
            self.sender,
            self.payload,
        )


@dataclass
class PBFTBlock:
    """Block đã được commit bởi ít nhất 2f + 1 replica phân biệt."""

    index: int
    prev_hash: str
    view: int
    seq: int
    data: dict[str, Any]
    timestamp: float
    hash: str
    commit_certificate: list[dict[str, Any]] = field(default_factory=list)

    @staticmethod
    def compute_hash(
        index: int,
        prev_hash: str,
        view: int,
        seq: int,
        data: dict[str, Any],
        timestamp: float,
    ) -> str:
        return _sha256_hex(
            {
                "index": index,
                "prev_hash": prev_hash,
                "view": view,
                "seq": seq,
                "data": data,
                "timestamp": timestamp,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "prev_hash": self.prev_hash,
            "view": self.view,
            "seq": self.seq,
            "data": self.data,
            "timestamp": self.timestamp,
            "hash": self.hash,
            "commit_certificate": list(self.commit_certificate),
        }


def _make_genesis_block() -> PBFTBlock:
    data = {"genesis": True}
    ts = 0.0
    h = PBFTBlock.compute_hash(0, _GENESIS_PREV_HASH, 0, 0, data, ts)
    return PBFTBlock(
        index=0,
        prev_hash=_GENESIS_PREV_HASH,
        view=0,
        seq=0,
        data=data,
        timestamp=ts,
        hash=h,
        commit_certificate=[],
    )


def _tampered_payload(payload: dict[str, Any], tag: str) -> dict[str, Any]:
    """Tạo payload bị chỉnh sửa phục vụ kiểm thử lỗi Byzantine."""
    bad = json.loads(_canonical_json(payload).decode("utf-8"))
    data = bad.get("data")
    if isinstance(data, dict):
        data = dict(data)
        data["_byzantine_tamper"] = tag
        bad["data"] = data
    else:
        bad["_byzantine_tamper"] = tag
    return bad


class PBFTReplica:
    """Một replica trong cụm PBFT n = 3f + 1."""

    def __init__(
        self,
        replica_id: int,
        n: int,
        shared_keys: dict[tuple[int, int], bytes],
        fault_mode: FaultMode = FaultMode.HONEST,
    ) -> None:
        self.replica_id = replica_id
        self.n = n
        self.f = (n - 1) // 3
        self.quorum = 2 * self.f + 1
        self._shared_keys = shared_keys
        self.fault_mode = fault_mode

        self.view = 0
        self.seq = 0
        self.chain: list[PBFTBlock] = [_make_genesis_block()]

        # Trạng thái theo từng lượt (view, seq)
        self._pre_prepare: dict[tuple[int, int], PBFTMessage] = {}
        self._prepares: dict[tuple[int, int], dict[int, PBFTMessage]] = {}
        self._commits: dict[tuple[int, int], dict[int, PBFTMessage]] = {}
        self._committed_keys: set[tuple[int, int]] = set()
        self._view_changes: dict[int, dict[int, PBFTMessage]] = {}

    @property
    def primary_id(self) -> int:
        return self.view % self.n

    def _pair_key(self, a: int, b: int) -> bytes:
        pair = (a, b) if a <= b else (b, a)
        return self._shared_keys[pair]

    def _sign_message(
        self,
        msg_type: str,
        view: int,
        seq: int,
        digest: str,
        payload: dict[str, Any],
    ) -> PBFTMessage:
        msg = PBFTMessage(
            msg_type=msg_type,
            view=view,
            seq=seq,
            digest=digest,
            sender=self.replica_id,
            payload=payload,
        )
        body = msg.body_bytes()
        for recipient in range(self.n):
            mac = _compute_mac(self._pair_key(self.replica_id, recipient), body)
            if self.fault_mode == FaultMode.BYZANTINE_FORGE_MAC:
                mac = "0" * 64 if mac != "0" * 64 else "f" * 64
            msg.authenticators[recipient] = mac
        return msg

    def _verify_mac(self, msg: PBFTMessage) -> bool:
        if not (0 <= msg.sender < self.n):
            return False
        supplied = msg.authenticators.get(self.replica_id)
        if not isinstance(supplied, str) or len(supplied) != 64:
            return False
        expected = _compute_mac(self._pair_key(msg.sender, self.replica_id), msg.body_bytes())
        return hmac.compare_digest(supplied, expected)

    def _validate_candidate_payload(self, seq: int, digest: str, payload: dict[str, Any]) -> bool:
        required = {"index", "prev_hash", "data", "timestamp"}
        if not isinstance(payload, dict) or set(payload.keys()) != required:
            return False
        expected_index = len(self.chain)
        if payload["index"] != expected_index or seq != expected_index:
            return False
        if payload["prev_hash"] != self.chain[-1].hash:
            return False
        if not isinstance(payload["data"], dict):
            return False
        if not isinstance(payload["timestamp"], (int, float)) or isinstance(payload["timestamp"], bool):
            return False
        try:
            computed = _sha256_hex(payload)
        except (TypeError, ValueError):
            return False
        return hmac.compare_digest(digest, computed)

    def create_pre_prepare(self, data: dict[str, Any], timestamp: float) -> dict[int, PBFTMessage]:
        """Primary tạo thông điệp PRE_PREPARE cho từng replica (tôn trọng fault_mode)."""
        if self.fault_mode == FaultMode.CRASH:
            return {}
        if self.replica_id != self.primary_id:
            raise PBFTConsensusError(
                f"Replica {self.replica_id} không phải primary của view {self.view} (primary={self.primary_id})"
            )

        next_seq = len(self.chain)
        base_payload = {
            "index": next_seq,
            "prev_hash": self.chain[-1].hash,
            "data": data,
            "timestamp": timestamp,
        }
        messages: dict[int, PBFTMessage] = {}
        if self.fault_mode == FaultMode.BYZANTINE_EQUIVOCATE:
            for recipient in range(self.n):
                branch = "A" if recipient % 2 == 0 else "B"
                bad_payload = _tampered_payload(base_payload, f"equivocate_{branch}")
                digest = _sha256_hex(bad_payload)
                messages[recipient] = self._sign_message("PRE_PREPARE", self.view, next_seq, digest, bad_payload)
            return messages

        if self.fault_mode == FaultMode.BYZANTINE_TAMPER:
            bad_payload = _tampered_payload(base_payload, "tamper_primary")
            digest = _sha256_hex(base_payload)  # Cố tình lệch digest so với payload
            msg = self._sign_message("PRE_PREPARE", self.view, next_seq, digest, bad_payload)
            return {r: msg for r in range(self.n)}

        digest = _sha256_hex(base_payload)
        msg = self._sign_message("PRE_PREPARE", self.view, next_seq, digest, base_payload)
        return {r: msg for r in range(self.n)}

    def handle_pre_prepare(self, msg: PBFTMessage) -> PBFTMessage | None:
        if self.fault_mode == FaultMode.CRASH:
            return None
        if msg.msg_type != "PRE_PREPARE":
            return None
        if msg.view != self.view or msg.sender != self.primary_id:
            return None
        if not self._verify_mac(msg):
            return None
        if not self._validate_candidate_payload(msg.seq, msg.digest, msg.payload):
            return None

        key = (msg.view, msg.seq)
        existing = self._pre_prepare.get(key)
        if existing is not None and existing.digest != msg.digest:
            # Chống equivocation: từ chối PRE_PREPARE thứ hai có digest khác trong cùng (view, seq)
            return None
        self._pre_prepare[key] = msg

        if self.fault_mode == FaultMode.BYZANTINE_TAMPER:
            bad_digest = "a" * 64 if msg.digest != "a" * 64 else "b" * 64
            return self._sign_message("PREPARE", msg.view, msg.seq, bad_digest, {})

        return self._sign_message("PREPARE", msg.view, msg.seq, msg.digest, {})

    def handle_prepare(self, msg: PBFTMessage) -> PBFTMessage | None:
        if self.fault_mode == FaultMode.CRASH:
            return None
        if msg.msg_type != "PREPARE" or msg.view != self.view:
            return None
        if not self._verify_mac(msg):
            return None
        key = (msg.view, msg.seq)
        pre = self._pre_prepare.get(key)
        if pre is None or pre.digest != msg.digest:
            return None

        bucket = self._prepares.setdefault(key, {})
        if msg.sender not in bucket:
            bucket[msg.sender] = msg

        # Đã prepared khi có 1 PRE_PREPARE hợp lệ + 2f PREPARE từ các replica phân biệt (tổng >= 2f + 1)
        signers = {pre.sender} | set(bucket.keys())
        if len(signers) >= self.quorum:
            if self.fault_mode == FaultMode.BYZANTINE_TAMPER:
                bad_digest = "c" * 64 if msg.digest != "c" * 64 else "d" * 64
                return self._sign_message("COMMIT", msg.view, msg.seq, bad_digest, {})
            return self._sign_message("COMMIT", msg.view, msg.seq, msg.digest, {})
        return None

    def handle_commit(self, msg: PBFTMessage) -> PBFTBlock | None:
        if self.fault_mode == FaultMode.CRASH:
            return None
        if msg.msg_type != "COMMIT" or msg.view != self.view:
            return None
        if not self._verify_mac(msg):
            return None
        key = (msg.view, msg.seq)
        if key in self._committed_keys:
            return None
        pre = self._pre_prepare.get(key)
        if pre is None or pre.digest != msg.digest:
            return None

        prep_signers = {pre.sender} | set(self._prepares.get(key, {}).keys())
        if len(prep_signers) < self.quorum:
            return None

        bucket = self._commits.setdefault(key, {})
        if msg.sender not in bucket:
            bucket[msg.sender] = msg

        if len(bucket) < self.quorum:
            return None

        payload = pre.payload
        block_hash = PBFTBlock.compute_hash(
            index=payload["index"],
            prev_hash=payload["prev_hash"],
            view=msg.view,
            seq=msg.seq,
            data=payload["data"],
            timestamp=payload["timestamp"],
        )
        cert = [
            {
                "replica_id": sid,
                "view": cm.view,
                "seq": cm.seq,
                "digest": cm.digest,
            }
            for sid, cm in sorted(bucket.items())
        ]
        block = PBFTBlock(
            index=payload["index"],
            prev_hash=payload["prev_hash"],
            view=msg.view,
            seq=msg.seq,
            data=json.loads(_canonical_json(payload["data"]).decode("utf-8")),
            timestamp=payload["timestamp"],
            hash=block_hash,
            commit_certificate=cert,
        )
        self.chain.append(block)
        self.seq = block.seq
        self._committed_keys.add(key)
        return block

    def create_view_change(self, new_view: int) -> PBFTMessage | None:
        if self.fault_mode == FaultMode.CRASH:
            return None
        if new_view <= self.view:
            return None
        payload = {
            "last_seq": self.chain[-1].seq,
            "last_hash": self.chain[-1].hash,
        }
        return self._sign_message("VIEW_CHANGE", new_view, self.chain[-1].seq, _sha256_hex(payload), payload)

    def handle_view_change(self, msg: PBFTMessage) -> PBFTMessage | None:
        if self.fault_mode == FaultMode.CRASH:
            return None
        if msg.msg_type != "VIEW_CHANGE" or msg.view <= self.view:
            return None
        if not self._verify_mac(msg):
            return None
        if _sha256_hex(msg.payload) != msg.digest:
            return None
        if msg.payload.get("last_hash") != self.chain[-1].hash:
            return None

        votes = self._view_changes.setdefault(msg.view, {})
        votes[msg.sender] = msg
        new_primary = msg.view % self.n
        if self.replica_id == new_primary and len(votes) >= self.quorum:
            proof = sorted(votes.keys())
            payload = {
                "view_change_senders": proof,
                "last_seq": self.chain[-1].seq,
                "last_hash": self.chain[-1].hash,
            }
            return self._sign_message("NEW_VIEW", msg.view, self.chain[-1].seq, _sha256_hex(payload), payload)
        return None

    def handle_new_view(self, msg: PBFTMessage) -> bool:
        if self.fault_mode == FaultMode.CRASH:
            return False
        if msg.msg_type != "NEW_VIEW" or msg.view <= self.view:
            return False
        if msg.sender != (msg.view % self.n):
            return False
        if not self._verify_mac(msg):
            return False
        if _sha256_hex(msg.payload) != msg.digest:
            return False
        senders = msg.payload.get("view_change_senders")
        if not isinstance(senders, list) or len(set(senders)) < self.quorum:
            return False
        if msg.payload.get("last_hash") != self.chain[-1].hash:
            return False
        self.view = msg.view
        return True

    def clear_round(self, view: int, seq: int) -> None:
        key = (view, seq)
        self._pre_prepare.pop(key, None)
        self._prepares.pop(key, None)
        self._commits.pop(key, None)

    def verify_chain(self) -> bool:
        """Kiểm tra toàn vẹn liên kết hash, cấu trúc genesis và chứng chỉ commit (>= 2f + 1)."""
        if not self.chain:
            return False
        genesis = self.chain[0]
        expected_genesis_hash = PBFTBlock.compute_hash(
            genesis.index, genesis.prev_hash, genesis.view, genesis.seq, genesis.data, genesis.timestamp
        )
        if (
            genesis.index != 0
            or genesis.prev_hash != _GENESIS_PREV_HASH
            or genesis.data != {"genesis": True}
            or genesis.hash != expected_genesis_hash
        ):
            return False

        prev_hash = genesis.hash
        for i, block in enumerate(self.chain[1:], start=1):
            try:
                computed = PBFTBlock.compute_hash(
                    block.index, block.prev_hash, block.view, block.seq, block.data, block.timestamp
                )
            except (TypeError, ValueError):
                return False
            if block.index != i or block.prev_hash != prev_hash or block.hash != computed:
                return False
            if not isinstance(block.commit_certificate, list):
                return False
            signers = {
                entry.get("replica_id")
                for entry in block.commit_certificate
                if isinstance(entry, dict)
                and entry.get("view") == block.view
                and entry.get("seq") == block.seq
                and isinstance(entry.get("replica_id"), int)
                and 0 <= entry["replica_id"] < self.n
            }
            if len(signers) < self.quorum:
                return False
            prev_hash = block.hash
        return True


class PBFTCluster:
    """Cụm PBFT in-process với n >= 3f + 1 replica và xác thực MAC theo cặp."""

    def __init__(self, n: int = 4, fault_modes: dict[int, FaultMode] | None = None) -> None:
        if n < 4:
            raise ValueError("PBFT yêu cầu tối thiểu n >= 4 replica (3f + 1 với f >= 1).")
        self.n = n
        self.f = (n - 1) // 3
        self.quorum = 2 * self.f + 1

        self._shared_keys: dict[tuple[int, int], bytes] = {}
        for i in range(n):
            for j in range(i, n):
                self._shared_keys[(i, j)] = secrets.token_bytes(32)

        modes = fault_modes or {}
        self.replicas: list[PBFTReplica] = [
            PBFTReplica(i, n, self._shared_keys, modes.get(i, FaultMode.HONEST))
            for i in range(n)
        ]

    @property
    def current_view(self) -> int:
        honest = [r.view for r in self.replicas if r.fault_mode == FaultMode.HONEST]
        return max(honest) if honest else self.replicas[0].view

    def _honest_replicas(self) -> list[PBFTReplica]:
        return [r for r in self.replicas if r.fault_mode == FaultMode.HONEST]

    def _run_round(self, data: dict[str, Any], timestamp: float) -> tuple[bool, PBFTBlock | None]:
        active_view = self.current_view
        primary = self.replicas[active_view % self.n]
        next_seq = max(r.chain[-1].seq for r in self._honest_replicas()) + 1

        # Pha 1: PRE_PREPARE
        pre_msgs = primary.create_pre_prepare(data, timestamp)
        if not pre_msgs:
            return False, None

        # Kiểm tra chống equivocation ở mức đồng thuận: nếu các backup trung thực nhận >= 2 digest
        # khác nhau trong cùng (view, seq) thì bỏ qua vòng này và kích hoạt view change.
        prepare_msgs: list[PBFTMessage] = []
        honest_digests: set[str] = set()
        for replica in self.replicas:
            msg = pre_msgs.get(replica.replica_id)
            if msg is None:
                continue
            prep = replica.handle_pre_prepare(msg)
            if prep is not None:
                prepare_msgs.append(prep)
                if replica.fault_mode == FaultMode.HONEST:
                    honest_digests.add(prep.digest)

        if len(honest_digests) > 1:
            for replica in self.replicas:
                replica.clear_round(active_view, next_seq)
            return False, None

        # Pha 2: PREPARE (broadcast tới mọi replica, thu thập COMMIT)
        commit_msgs: list[PBFTMessage] = []
        for prep in prepare_msgs:
            for replica in self.replicas:
                cm = replica.handle_prepare(prep)
                if cm is not None:
                    commit_msgs.append(cm)

        # Pha 3: COMMIT (cần >= 2f + 1 chữ ký COMMIT phân biệt để ghi block)
        committed_by_honest: dict[int, PBFTBlock] = {}
        for cm in commit_msgs:
            for replica in self.replicas:
                blk = replica.handle_commit(cm)
                if blk is not None and replica.fault_mode == FaultMode.HONEST:
                    committed_by_honest[replica.replica_id] = blk

        honest = self._honest_replicas()
        if not honest or len(committed_by_honest) != len(honest):
            for replica in self.replicas:
                replica.clear_round(active_view, next_seq)
            return False, None

        hashes = {b.hash for b in committed_by_honest.values()}
        if len(hashes) != 1:
            raise PBFTConsensusError("Phát hiện phân nhánh bất thường giữa các replica trung thực.")
        return True, next(iter(committed_by_honest.values()))

    def trigger_view_change(self, new_view: int) -> bool:
        """Thực hiện giao thức VIEW_CHANGE -> NEW_VIEW sang new_view."""
        vc_msgs: list[PBFTMessage] = []
        for replica in self.replicas:
            msg = replica.create_view_change(new_view)
            if msg is not None:
                vc_msgs.append(msg)

        new_view_msg: PBFTMessage | None = None
        for vc in vc_msgs:
            for replica in self.replicas:
                nv = replica.handle_view_change(vc)
                if nv is not None and new_view_msg is None:
                    new_view_msg = nv

        if new_view_msg is None:
            return False

        accepted = 0
        for replica in self.replicas:
            if replica.handle_new_view(new_view_msg):
                accepted += 1
        return accepted >= self.quorum

    def propose(self, data: dict[str, Any], timestamp: float | None = None) -> PBFTBlock:
        """Đề xuất và đồng thuận một block mới. Fail-closed nếu không đạt quorum 2f + 1."""
        if not isinstance(data, dict):
            raise ValueError("Dữ liệu block PBFT phải là dict.")
        ts = time.time() if timestamp is None else float(timestamp)

        for attempt in range(self.n):
            ok, block = self._run_round(data, ts)
            if ok and block is not None:
                return block
            if attempt < self.n - 1:
                next_view = self.current_view + 1
                if not self.trigger_view_change(next_view):
                    raise PBFTConsensusError(
                        f"Không đạt quorum {self.quorum}/{self.n} khi chuyển sang view {next_view}."
                    )
        raise PBFTConsensusError(
            f"Không thể đạt đồng thuận PBFT sau {self.n} view (quorum={self.quorum}/{self.n})."
        )

    def verify_cluster(self) -> bool:
        """Kiểm tra toàn vẹn từng replica trung thực và bảo đảm mọi chuỗi hoàn toàn trùng nhau."""
        honest = self._honest_replicas()
        if len(honest) < self.quorum:
            return False
        ref_hashes: list[str] | None = None
        for replica in honest:
            if not replica.verify_chain():
                return False
            chain_hashes = [b.hash for b in replica.chain]
            if ref_hashes is None:
                ref_hashes = chain_hashes
            elif chain_hashes != ref_hashes:
                return False
        return True

    def export_chain(self, replica_id: int = 0) -> list[dict[str, Any]]:
        return [b.to_dict() for b in self.replicas[replica_id].chain]


class PBFTBallotLedger(PBFTCluster):
    """Sổ cái cam kết phiếu bầu dùng đồng thuận PBFT cục bộ (tuân thủ A02)."""

    def add_ballot_commitment(
        self,
        commit: str,
        batch_id: str | None = None,
        timestamp: float | None = None,
    ) -> PBFTBlock:
        if not isinstance(commit, str) or not _COMMIT_HEX_RE.fullmatch(commit):
            raise ValueError("commit phải là chuỗi hex chữ thường đúng 64 ký tự (SHA-256).")
        payload: dict[str, Any] = {"type": "ballot_commitment", "commit": commit}
        if batch_id is not None:
            if not isinstance(batch_id, str) or not batch_id:
                raise ValueError("batch_id phải là chuỗi không rỗng.")
            payload["batch_id"] = batch_id
        return self.propose(payload, timestamp=timestamp)
