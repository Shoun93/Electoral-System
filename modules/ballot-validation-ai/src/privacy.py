"""
A02 — Quyền riêng tư của kết quả đầu ra (A-AC-02).

  - PD-06(a): image_sha256 chỉ nằm trong cam kết và private data. Không có ánh xạ tên file <-> pseudo_id.
    hashchain.json chỉ chứa cam kết.
  - PD-05(a): chỉ xử lý dữ liệu giả lập. Ảnh giả lập có trường định danh giả cạnh ô đánh dấu (A-006).
  - Chỉ file SHAREABLE được rời khỏi thư mục bảo vệ, qua export_shareable():
        python src/privacy.py <results_dir>/runs/<run_id> <thư mục mới>

Giới hạn, không được diễn giải thành bằng chứng về bí mật lá phiếu:
  - Người giữ ảnh gốc hoặc ảnh đánh dấu, thành viên private data (Org2, Org3) và người vận hành nằm ngoài phạm vi bảo vệ.
  - Thành viên kênh thấy cặp pseudoID và commitment, thứ tự giao dịch và số phiếu của lô.
  - cache/*.npz và dataset.npz giữ thứ tự đầu vào; chỉ quyền truy cập bảo vệ chúng.
"""
import fnmatch
import hashlib
import json
import os
import re
import secrets
import sys

import commitment as cm
import fabric_integration as fi
import secrets_store as sec
from manifest import write_exclusive

SYNTHETIC_ORIGIN = "SYNTHETIC_RESEARCH_ONLY"
EVALUATION_LABEL = "đánh giá kỹ thuật trên dữ liệu giả lập"      # quyết định PM 2026-12-23 13:36

SHAREABLE, AUDIT_RESTRICTED, LOCAL_SECRET = "SHAREABLE", "AUDIT_RESTRICTED", "LOCAL_SECRET"
# Mọi file mà pipeline và predict.py tạo ra, theo vị trí. Mỗi * khớp đúng một cấp thư mục.
ARTIFACT_CLASSES = {
    "run": {"fabric_batch.json": SHAREABLE, "hashchain.json": AUDIT_RESTRICTED, "metrics.json": AUDIT_RESTRICTED,
            "manifest.json": AUDIT_RESTRICTED, "thresholds.json": AUDIT_RESTRICTED,
            "models/*": AUDIT_RESTRICTED, "predictions.csv": LOCAL_SECRET,
            "oof_predictions.csv": LOCAL_SECRET, "log.txt": LOCAL_SECRET, "detections.jsonl": LOCAL_SECRET,
            "ablation_outer_oof.npz": LOCAL_SECRET, "ablation_observed_test.npz": LOCAL_SECRET,
            "cnn_history.json": AUDIT_RESTRICTED},
    "results": {"metrics_log.json": AUDIT_RESTRICTED, "TEST_OBSERVED.json": AUDIT_RESTRICTED,
                "latest_run.txt": AUDIT_RESTRICTED, "cache/*": LOCAL_SECRET, "annotated/*.png": LOCAL_SECRET},
    "secrets": {"*/ballot_salts_SECRET_LOCAL_ONLY.enc": LOCAL_SECRET, "keys/*.dek.json": LOCAL_SECRET,
                "custodian_log/*.json": AUDIT_RESTRICTED},
    "processed": {"dataset.npz": LOCAL_SECRET},
    "csv": {"*.csv": LOCAL_SECRET},
    "export": {"fabric_batch.json": SHAREABLE, "export_manifest.json": SHAREABLE},
}

# Các khóa định danh / tên file không được phép xuất hiện cùng pseudo_id hoặc commit.
IDENTITY_OR_FILE_KEYS = frozenset({
    "file", "filename", "file_name", "image_path", "image_file", "raw_path",
    "voter_id", "voterId", "cccd", "cmnd", "name", "full_name", "dob", "birthdate",
})

LINKING_KEYS = frozenset({
    "pseudo_id", "pseudoId", "commit", "commits", "refs",
})

# Khóa có đuôi này được coi là tên file ảnh (các đuôi predict.py nhận).
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
BATCH_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{1,128}")

# Danh sách trường đóng của hashchain.json.
BALLOT_BLOCK_FIELDS = frozenset({"type", "commit"})
ANCHOR_HASH_FIELDS = frozenset(f"{n}_sha256" for n in ("hybrid_c45", "mark_cnn", "stray_template", "manifest"))
ANCHOR_BLOCK_FIELDS = ANCHOR_HASH_FIELDS | {"type", "evaluation_label"}
BLOCK_KEYS = frozenset({"index", "timestamp", "data", "prev_hash", "nonce", "difficulty", "hash"})   # Block.to_dict


class PrivacyPolicyError(RuntimeError):
    """Vi phạm chính sách quyền riêng tư (ví dụ PD-05a synthetic-only)."""


class UnlinkabilityViolationError(PrivacyPolicyError):
    """Phát hiện rò rỉ liên kết filename<->pseudo_id hoặc bản rõ trên artifact công khai (PD-06a)."""


def check_synthetic_only_policy(dataset_origin):
    """Thực thi PD-05(a): chỉ cho phép dữ liệu tổng hợp (`SYNTHETIC_RESEARCH_ONLY`).
    Từ chối fail-closed mọi nguồn dữ liệu bầu cử thật / chưa xác định."""
    if dataset_origin != SYNTHETIC_ORIGIN:
        raise PrivacyPolicyError(
            f"PD-05(a) fail-closed: chỉ cho phép nguồn dữ liệu '{SYNTHETIC_ORIGIN}', "
            f"nhận được {dataset_origin!r} (cần xác nhận pháp lý trước khi dùng phiếu thật)."
        )
    return True


def _walk_check_no_map(obj, identity=frozenset(), linking=frozenset(), file_key=False):
    """Ba đối số sau gom những gì đã thấy từ gốc tới đây, nên hai khóa ở trên/dưới nhau cũng bị bắt."""
    if isinstance(obj, dict):
        identity |= obj.keys() & IDENTITY_OR_FILE_KEYS
        linking |= obj.keys() & LINKING_KEYS
        file_key = file_key or any(str(k).lower().endswith(IMAGE_EXTS) for k in obj)
        if linking and (identity or file_key):
            # Chỉ nêu khóa thuộc danh sách đóng; tên file và đường dẫn khóa không vào thông báo.
            found = sorted(identity) + (["<khóa dạng tên file ảnh>"] if file_key else [])
            raise UnlinkabilityViolationError(
                f"Phát hiện ánh xạ bị cấm: khóa định danh/tệp {found} cùng nhánh với {sorted(linking)} (PD-06a)."
            )
        obj = obj.values()
    elif not isinstance(obj, (list, tuple)):
        return
    for item in obj:
        _walk_check_no_map(item, identity, linking, file_key)


def check_no_filename_pseudo_id_map(artifact_obj, known_filenames=None):
    """Kiểm tra đệ quy artifact không chứa ánh xạ `filename <-> pseudo_id` và không rò tên file."""
    _walk_check_no_map(artifact_obj)
    if known_filenames:
        serialized = json.dumps(artifact_obj, ensure_ascii=False, sort_keys=True)
        for fn in known_filenames:
            if not fn:
                continue
            base = os.path.basename(str(fn))
            if base and base in serialized:
                raise UnlinkabilityViolationError("Phát hiện tên tệp rò rỉ trong artifact công khai/sổ cái (PD-06a).")
    return True


def check_hashchain_no_plaintext(blocks):
    """Thực thi PD-06(a): `hashchain.json` chỉ có genesis, neo mô hình và cam kết, mỗi loại đúng danh sách trường."""
    if not isinstance(blocks, list) or not blocks:
        raise UnlinkabilityViolationError("hashchain rỗng hoặc sai định dạng.")
    for idx, blk in enumerate(blocks):
        data = blk.get("data") if isinstance(blk, dict) else getattr(blk, "data", None)
        if not isinstance(data, dict):
            raise UnlinkabilityViolationError(f"Block {idx} trong hashchain không có data dạng object.")
        if isinstance(blk, dict) and not blk.keys() <= BLOCK_KEYS:
            raise UnlinkabilityViolationError(f"Block {idx} trong hashchain có khóa ngoài danh sách (PD-06a).")
        if idx == 0:
            # `is True`: 1 == True trong Python.
            ok = data.keys() == {"genesis"} and data["genesis"] is True
        elif data.get("type") == "ballot_commitment":
            batch_id = data.get("batch_id", "-")          # không bắt buộc
            ok = (BALLOT_BLOCK_FIELDS <= data.keys() <= BALLOT_BLOCK_FIELDS | {"batch_id"}
                  and isinstance(batch_id, str) and BATCH_TOKEN_RE.fullmatch(batch_id))
            if ok:
                cm.validate_hex(f"block[{idx}].commit", data["commit"], cm.SHA256_SIZE)
        elif data.get("type") == "model_anchor":
            ok = data.keys() == ANCHOR_BLOCK_FIELDS and data["evaluation_label"] == EVALUATION_LABEL
            if ok:
                for name in sorted(ANCHOR_HASH_FIELDS):
                    cm.validate_hex(f"block[{idx}].{name}", data[name], cm.SHA256_SIZE)
        else:
            ok = False
        if not ok:
            raise UnlinkabilityViolationError(f"Block {idx} trong hashchain sai loại hoặc sai danh sách trường (PD-06a).")
    return True


def shuffled(rows):
    """Bản sao theo thứ tự ngẫu nhiên từ hệ điều hành, không phụ thuộc seed trong cấu hình."""
    rows = list(rows)
    secrets.SystemRandom().shuffle(rows)
    return rows


def classify(location, relpath):
    """Lớp của một file. PrivacyPolicyError nếu file không có trong ARTIFACT_CLASSES."""
    parts = relpath.replace(os.sep, "/").split("/")
    for pattern, artifact_class in ARTIFACT_CLASSES[location].items():
        expected = pattern.split("/")
        if len(parts) == len(expected) and all(map(fnmatch.fnmatchcase, parts, expected)):
            return artifact_class
    raise PrivacyPolicyError(f"File chưa được phân loại: {location}/{relpath}")


def export_shareable(run_dir, out_dir):
    """Chép các file SHAREABLE của một run hoàn tất vào thư mục mới, kèm export_manifest.json.

    Dừng trước khi ghi nếu run có file chưa phân loại, hoặc fabric_batch.json sai hợp đồng hay khác manifest."""
    names = [os.path.relpath(os.path.join(root, name), run_dir)
             for root, _, files in os.walk(run_dir) for name in files]
    shareable = sorted(name for name in names if classify("run", name) == SHAREABLE)
    if "fabric_batch.json" not in shareable:
        raise PrivacyPolicyError("run không có fabric_batch.json")
    with open(os.path.join(run_dir, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    check_synthetic_only_policy(manifest.get("data_origin"))
    contents = {}
    for name in shareable:
        path = os.path.join(run_dir, name)
        with open(path, "rb") as f:
            contents[name] = f.read()
        if hashlib.sha256(contents[name]).hexdigest() != manifest["artifacts"].get(name):
            raise PrivacyPolicyError(f"{name} khác SHA-256 trong manifest")
    valid = False
    try:
        batch = json.loads(contents["fabric_batch.json"])
        check_no_filename_pseudo_id_map(batch)
        fi.verify_batch_parity(batch)
        valid = True
    except ValueError:
        pass
    if not valid:                               # ném ngoài except: lỗi cũ lặp lại giá trị và tên trường của file
        raise PrivacyPolicyError("fabric_batch.json sai hợp đồng")
    for field in ("batch_id", "set_id"):
        if not BATCH_TOKEN_RE.fullmatch(batch[field]):
            raise PrivacyPolicyError(f"{field} chỉ được gồm chữ, số, '_' và '-', tối đa 128 ký tự")
    out_dir = sec.assert_outside_git_worktree(out_dir)
    os.mkdir(out_dir)
    for name, data in contents.items():
        with open(os.path.join(out_dir, name), "xb") as f:
            f.write(data)
    write_exclusive(os.path.join(out_dir, "export_manifest.json"), json.dumps(
        {"schema_version": 1, "evaluation_label": EVALUATION_LABEL,
         "files": {name: manifest["artifacts"][name] for name in contents}},
        ensure_ascii=False, indent=1))
    return out_dir


def audit_run_privacy(fabric_batch, hashchain_blocks, known_filenames=None):
    """Kiểm toán tổng hợp A02 + I01a cho các artifact công khai của một lần chạy."""
    fi.verify_batch_parity(fabric_batch)
    check_no_filename_pseudo_id_map(fabric_batch, known_filenames=known_filenames)
    check_hashchain_no_plaintext(hashchain_blocks)
    check_no_filename_pseudo_id_map(hashchain_blocks, known_filenames=known_filenames)
    return {
        "schema_version": "A02-AUDIT-v1",
        "fabric_batch_ok": True,
        "hashchain_no_plaintext_ok": True,
        "no_filename_pseudo_id_map_ok": True,
        "checked_commit_count": fabric_batch["count"],
    }


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    if len(sys.argv) != 3:
        sys.exit("Cách dùng: python src/privacy.py <results_dir>/runs/<run_id> <thư mục mới>")
    print("Đã xuất vào", export_shareable(*sys.argv[1:]))
