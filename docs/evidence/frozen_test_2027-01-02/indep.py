"""Chấm một lần một bộ giả lập mới bằng mô hình đã đóng băng. Không huấn luyện, không chọn gì.

    python indep.py freeze  REPO                       ghi FREEZE.json cạnh file này
    python indep.py predict REPO DIR SEED FREEZE_SHA   dự đoán, khóa bộ dữ liệu và dự đoán vào DIR/seal.json
    python indep.py score   REPO DIR SEAL_SHA          mở nhãn, ghi DIR/result.json

Chỉ khi PM đã duyệt một bản sửa của riêng file này: thêm SHA-256 của bản sửa làm tham số cuối của predict hoặc score.

REPO: thư mục git của dự án. DIR: nơi bộ sinh đã ghi DIR/data, nằm ngoài REPO. Mọi lần gọi predict và score ghi vào DIR/attempts.log.
"""
import collections
import csv
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FREEZE = os.path.join(HERE, "FREEZE.json")
STARTED = os.path.join(HERE, "STARTED.json")             # seed và thư mục duy nhất của phép này
PER_LABEL, SEEN_SEED = 500, 980488002
MODULE, GENERATOR = "modules/ballot-validation-ai", "dataset/generate_dataset.py"
ARTIFACTS = ("manifest.json", "thresholds.json", "models/mark_cnn.pt", "models/hybrid_c45.json",
             "models/stray_template.npz")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True).stdout


def state(repo):
    """Mọi thứ quyết định một dự đoán: mã, run, mô hình, ngưỡng, thư viện, thiết bị và chính file này."""
    lines = git(repo, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", MODULE, GENERATOR).splitlines()
    odd = [s for s in lines if not (s.startswith("!! ") and (s[3:].startswith(MODULE + "/data/") or "/__pycache__/" in s))]
    if odd:
        sys.exit(f"Module có {len(odd)} file bị sửa hoặc nằm ngoài git, ví dụ: {odd[0]}")
    import cv2
    import numpy
    import PIL
    import torch
    module = os.path.join(repo, MODULE)
    sys.path[:0] = [module, os.path.join(module, "src")]
    os.chdir(module)
    from config import CFG, abspath
    from train_cnn import DEVICE
    import manifest as mf
    run = mf.latest_run_dir(abspath(CFG["results_dir"]))
    return {
        "commit": git(repo, "rev-parse", "HEAD").strip(),
        "code": {p: git(repo, "rev-parse", f"HEAD:{p}").strip() for p in (MODULE, GENERATOR)},
        "run_id": os.path.basename(run), "artifacts": {n: sha(os.path.join(run, n)) for n in ARTIFACTS},
        "runtime": {"torch": torch.__version__, "numpy": numpy.__version__, "cv2": cv2.__version__,
                    "pillow": PIL.__version__,
                    "python": sys.version.split()[0], "device": DEVICE,
                    "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else None},
        "protocol_sha256": sha(os.path.join(HERE, "PROTOCOL.md")), "script_sha256": sha(os.path.abspath(__file__))}


def check_frozen(repo, freeze_sha, approved_script=None):
    """approved_script: SHA-256 PM đã duyệt cho bản sửa của file này; chỉ miễn đúng mục script_sha256."""
    if sha(FREEZE) != freeze_sha:
        sys.exit("FREEZE.json không khớp SHA-256 PM đã ký")
    now = state(repo)
    with open(FREEZE, encoding="utf-8") as f:
        then = json.load(f)
    if approved_script:
        then["script_sha256"] = approved_script
    changed = [k for k in now if now[k] != then.get(k)]
    if changed or now.keys() != then.keys():
        sys.exit(f"Khác bản đóng băng: {changed}. Dừng.")


def data_state(folder):
    """Băm byte của bộ dữ liệu. File nhãn chỉ được băm ở đây, không được đọc nội dung."""
    data = os.path.join(folder, "data")
    raw = hashlib.sha256()
    names = sorted(os.listdir(os.path.join(data, "raw")))
    for name in names:
        raw.update(f"{name}\0{sha(os.path.join(data, 'raw', name))}\n".encode())
    with open(os.path.join(data, "metadata", "rules.json"), encoding="utf-8") as f:
        seed = json.load(f)["seed"]
    return {"seed": seed, "n_images": len(names), "raw_sha256": raw.hexdigest(),
            "labels_sha256": sha(os.path.join(data, "labels", "all.csv")),
            "boxes_sha256": sha(os.path.join(data, "labels", "boxes.json"))}


def write_new(path, text):
    """Ghi trọn vẹn hoặc không ghi gì; không bao giờ ghi đè."""
    partial = f"{path}.partial-{os.getpid()}"
    try:
        with open(partial, "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.link(partial, path)
    finally:
        if os.path.exists(partial):
            os.unlink(partial)


def log(folder, event):
    with open(os.path.join(folder, "attempts.log"), "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now(datetime.timezone.utc).isoformat()} {event}\n")


def refuse_existing(folder, path):
    if os.path.lexists(path):
        log(folder, f"refused: {os.path.basename(path)} exists")
        sys.exit(f"Đã có {path}: bước này chỉ chạy một lần")


def predict(repo, folder, seed, freeze_sha, approved_script=None):
    out, seal = os.path.join(folder, "predictions.jsonl"), os.path.join(folder, "seal.json")
    log(folder, f"predict start seed={seed} freeze={freeze_sha} script={sha(os.path.abspath(__file__))}")
    refuse_existing(folder, seal)
    if not 10**8 <= seed < 10**9 or seed == SEEN_SEED:
        sys.exit(f"Seed phải có đúng 9 chữ số và khác {SEEN_SEED}")
    check_frozen(repo, freeze_sha, approved_script)
    if os.path.exists(out):                              # hỏng giữa lúc ghi dự đoán và lúc khóa: giữ file cũ, làm lại
        kept = f"predictions.unsealed-{sha(out)[:12]}.jsonl"
        os.replace(out, os.path.join(folder, kept))
        log(folder, f"unsealed predictions kept as {kept}")
    before = data_state(folder)
    if before["seed"] != seed or before["n_images"] != 5 * PER_LABEL:
        sys.exit(f"Bộ dữ liệu có seed {before['seed']}, {before['n_images']} ảnh; cần seed {seed}, {5 * PER_LABEL} ảnh")
    only = json.dumps({"seed": seed, "folder": os.path.realpath(folder), "data": before}, indent=1) + "\n"
    if not os.path.exists(STARTED):
        write_new(STARTED, only)
    with open(STARTED, encoding="utf-8") as f:
        if f.read() != only:
            log(folder, "refused: another seed, folder or dataset was started")
            sys.exit(f"Phép này đã bắt đầu với bộ khác, xem {STARTED}")
    import predict as P
    raw = os.path.join(folder, "data", "raw")
    layouts = P.load_layouts(os.path.join(folder, "data", "labels", "boxes.json"))
    names = sorted(os.listdir(raw))
    if set(names) != set(layouts):
        sys.exit("Ảnh và boxes.json không khớp nhau")
    c45, cnn, th = P.load_models()
    no_rule = {**th, "quality_max_specks": float("inf"), "quality_min_edge": float("-inf")}     # chỉ để báo cáo kèm
    lines = []
    for i, name in enumerate(names, 1):
        r = P.predict_one(os.path.join(raw, name), c45, cnn, th, layouts)
        q = P.predict_one(os.path.join(raw, name), c45, cnn, no_rule, layouts)
        lines.append(json.dumps({"file": name, "label": r["technical_label"], "status": r["status"],
                                 "label_no_rule": q["technical_label"], "status_no_rule": q["status"]}))
        if i % 250 == 0:
            print(f"{i}/{len(names)}", flush=True)
    if data_state(folder) != before:
        sys.exit("Bộ dữ liệu bị đổi trong lúc dự đoán")
    write_new(out, "\n".join(lines) + "\n")
    write_new(seal, json.dumps({"freeze_sha256": freeze_sha, "data": before, "predictions_sha256": sha(out)}, indent=1) + "\n")
    log(folder, f"predict done seal={sha(seal)}")
    print("SEAL_SHA (gửi hoặc ghi lại TRƯỚC khi chấm):", sha(seal))


def score(repo, folder, seal_sha, approved_script=None):
    out, seal, result = (os.path.join(folder, n) for n in ("predictions.jsonl", "seal.json", "result.json"))
    log(folder, f"score start seal={seal_sha} script={sha(os.path.abspath(__file__))}")
    refuse_existing(folder, result)
    if sha(seal) != seal_sha:
        sys.exit("seal.json không khớp SHA-256 đã ghi")
    with open(seal, encoding="utf-8") as f:
        sealed = json.load(f)
    if sha(out) != sealed["predictions_sha256"] or data_state(folder) != sealed["data"]:
        sys.exit("Dự đoán hoặc bộ dữ liệu đã bị đổi sau khi khóa")
    check_frozen(repo, sealed["freeze_sha256"], approved_script)
    import numpy as np
    from config import CFG
    from decision import limits_status, screening_report
    labels, bad = CFG["labels"], CFG["decision"]["invalid_labels"]
    with open(out, encoding="utf-8") as f:
        pred = {r["file"]: r for r in map(json.loads, f)}
    with open(os.path.join(folder, "data", "labels", "all.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(pred) or {r["file"] for r in rows} != set(pred):
        sys.exit("Dự đoán và nhãn không cùng tập phiếu")
    if collections.Counter(r["label"] for r in rows) != dict.fromkeys(labels, PER_LABEL):
        sys.exit(f"Bộ dữ liệu không có đúng {PER_LABEL} phiếu mỗi nhãn")
    y = np.array([labels.index(r["label"]) for r in rows])
    found = [pred[r["file"]] for r in rows]
    p = np.array([labels.index(r["label"]) if r["label"] in labels else -1 for r in found])      # -1: ảnh lỗi
    pending = np.array([r["status"] != "AUTO_CLASSIFIED" for r in found])
    if (~pending & (p < 0)).any():
        sys.exit("Có phiếu tự động nhận mà không có nhãn")
    pending0 = np.array([r["status_no_rule"] != "AUTO_CLASSIFIED" for r in found])
    if any(r["label"] != r["label_no_rule"] for r in found) or (pending0 & ~pending).any():
        sys.exit("Luật chất lượng ảnh đổi nhãn hoặc rút phiếu khỏi danh sách chờ duyệt")
    keys = ("coverage", "selective_risk", "invalid_interception_rate")
    report = screening_report(y, p, pending, invalid_labels=bad)
    plain, added = screening_report(y, p, pending0, invalid_labels=bad), pending & ~pending0
    groups = np.unique([r["group_id"] for r in rows], return_inverse=True)[1]
    members = [np.flatnonzero(groups == g) for g in range(groups.max() + 1)]
    rng = np.random.default_rng(42)
    draws = {k: [] for k in keys}
    for _ in range(2000):
        at = np.concatenate([members[g] for g in rng.integers(len(members), size=len(members))])
        d = screening_report(y[at], p[at], pending[at], invalid_labels=bad)
        for k in keys:
            if d[k] is not None:
                draws[k].append(d[k])
    wrong = ~pending & (p != y)
    shown = (*keys, "n", "n_auto", "n_wrong_auto", "n_invalid", "n_intercepted")
    text = json.dumps({
        "evaluation_label": "đánh giá kỹ thuật trên dữ liệu giả lập", "limits": limits_status(report),
        "report": {k: report[k] for k in shown},
        "without_quality_rule_report_only": {**{k: plain[k] for k in shown}, "added_to_review": int(added.sum()),
                                             "added_read_right": int((added & (p == y)).sum())},
        "bootstrap_group_95": {k: [round(float(v), 4) for v in np.percentile(q, [2.5, 97.5])] if q else None
                               for k, q in draws.items()},
        "bootstrap_undefined_draws": {k: 2000 - len(q) for k, q in draws.items()},
        "unreadable": int((p < 0).sum()), "groups": len(members),
        "per_class": {n: {"n": int((y == k).sum()), "auto": int((~pending & (y == k)).sum()),
                          "wrong": int((wrong & (y == k)).sum())} for k, n in enumerate(labels)},
        "auto_errors": {f"{labels[a]}->{labels[b]}": int((wrong & (y == a) & (p == b)).sum())
                        for a in range(5) for b in range(5) if (wrong & (y == a) & (p == b)).any()},
        "seal_sha256": seal_sha, "scored_by_script_sha256": sha(os.path.abspath(__file__)), **sealed}, ensure_ascii=False, indent=1, allow_nan=False)
    write_new(result, text + "\n")
    log(folder, f"score done result={sha(result)}")
    print(text)


def main(argv):
    if argv[:1] == ["freeze"] and len(argv) == 2:
        write_new(FREEZE, json.dumps(state(os.path.abspath(argv[1])), ensure_ascii=False, indent=1) + "\n")
        print("FREEZE_SHA:", sha(FREEZE))
    elif argv[:1] == ["predict"] and len(argv) in (5, 6):
        predict(os.path.abspath(argv[1]), os.path.abspath(argv[2]), int(argv[3]), *argv[4:])
    elif argv[:1] == ["score"] and len(argv) in (4, 5):
        score(os.path.abspath(argv[1]), os.path.abspath(argv[2]), *argv[3:])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
