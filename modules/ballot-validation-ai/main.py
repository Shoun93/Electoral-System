"""
PIPELINE AI — Phase 1 safeguards.
Full model/OOF execution is blocked until PM policy approval and separate OOF authorization.
Observed Test is descriptive only, never an acceptance/selection source.
Artifact của mỗi lần chạy nằm trong results/runs/<run_id>/ (không ghi đè), kèm manifest.json.
"""
import contextlib, csv, datetime, hashlib, io, itertools, json, os, secrets, shutil, sys, tempfile
import time, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import numpy as np
import torch
from config import CFG, abspath
from preprocess import dataset_key, image_path, load_dataset, read_gray, split_train_val
from cache import compute_cache_key, load_mark_prob_cache, save_mark_prob_cache
from baselines import train_baselines
from train_c45 import train_c45
from train_cnn import DEVICE, train_cnn, predict_cnn, oof_mark_probs, predict_marks_ensemble
from stray_cnn import load_inputs, oof_stray, predict_ensemble
from evaluate import blank_report, invalid_to_valid_report, mark_box_report, summarize
from decision import (SELECTION_ONLY, PolicyNotApprovedError, confidences, is_pending, limits_status,
                      nested_group_oof, oof_c45, review_by_mark_count, screening_report, select_final)
from hashchain import HashChain, sha256_file
import manifest as mf
import commitment as cm
import fabric_integration as fi
import opening_store as opstore
import privacy
import secrets_store as sec
import merkle
from monitor import check_drift, log_run
from feature_c45 import HYBRID_NAMES, hybrid_features
from legal_label import assign_legal_label
from reason_codes import RULE_OWNER, RULE_STATUS, ballot_detections

LIBS = ["numpy", "scipy", "scikit-learn", "torch", "opencv-python", "opencv-python-headless", "joblib", "PyYAML"]

def _require_pipeline_authorization():
    decision = CFG.get("decision", {})
    if decision.get("acceptance_policy_approved") is not True:
        raise PolicyNotApprovedError("Pipeline bị khóa: PM chưa phê duyệt định nghĩa INVALID và các ngưỡng nghiệm thu.")
    if decision.get("oof_selection_authorized") is not True:
        raise PolicyNotApprovedError("Pipeline bị khóa: OOF/model-threshold selection cần PM phê duyệt riêng.")
    if decision.get("nested_oof_selection_implemented") is not True:
        raise PolicyNotApprovedError("Pipeline bị khóa: cờ nested_oof_selection_implemented chưa được mở; flat OOF selection bị cấm.")

def _file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def _cached_ensemble(cache_dir, name, arrays, config, seed, folds, expected_rows, compute):
    """Xác suất + checkpoint các fold; chỉ dùng lại khi khóa dữ liệu, cấu hình, mã và checkpoint khớp."""
    checkpoint = os.path.join(cache_dir, f"{name}_cnn.pt")
    probs_path = os.path.join(cache_dir, f"{name}_probs.npz")
    def key():
        return compute_cache_key(arrays, config, _file_sha256(checkpoint), seed=seed, folds=folds)
    if os.path.isfile(checkpoint):
        cached = load_mark_prob_cache(probs_path, key(), expected_rows)
        if cached is not None:
            print(f"[cache] hit: {name}")
            return cached, checkpoint
    probs, models = compute()
    os.makedirs(cache_dir, exist_ok=True)
    torch.save([model.state_dict() for model in models], checkpoint)
    save_mark_prob_cache(probs_path, key(), probs["tr"], probs["va"], probs["te"])
    return probs, checkpoint

@contextlib.contextmanager
def _stage(name):
    """Một dòng khi bắt đầu, một dòng khi xong: thời gian, không số đo và không dữ liệu phiếu."""
    print(f"[bước] {name}: bắt đầu", flush=True)
    started = time.monotonic()
    yield
    print(f"[bước] {name}: xong sau {time.monotonic() - started:.1f} s", flush=True)

def _log_traceback(error):
    """Ghi vào log.txt loại lỗi và các dòng mã. Không ghi thông báo: nó có thể mang tên file ảnh hay bí mật (A02)."""
    frames = "".join(f'  File "{os.path.basename(f.filename)}", line {f.lineno}, in {f.name}\n    {f.line}\n'
                     for f in traceback.extract_tb(error.__traceback__))
    with contextlib.suppress(OSError):          # đĩa đầy: giữ lỗi gốc
        print(f"Traceback (không kèm thông báo lỗi):\n{frames}{type(error).__name__}", flush=True)

def _utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def _csv_text(header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows(rows)
    return buffer.getvalue()

def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, default=lambda o: o.item())

DETECTION_FIELDS = ("reason_code", "implementation_status", "detection_method", "review_status", "confidence",
                    "rule_version")

def _write_label_arrays(path, role, y, groups, predictions, pending):
    """Mảng nhãn cho src/ablation.py. Mỗi file một thứ tự dòng ngẫu nhiên và một bộ mã nhóm ngẫu nhiên riêng:
    group_id có thể chứa nhãn hoặc tên."""
    order = np.array(privacy.shuffled(range(len(y))))
    codes = {g: secrets.token_hex(8) for g in np.unique(groups.astype(str))}
    buffer = io.BytesIO()
    np.savez(buffer, partition_role=role, reference="c45_manual", y_true=np.asarray(y, int)[order],
             groups=np.array([codes[str(g)] for g in groups])[order],
             **{f"pred_{n}": np.asarray(p, int)[order] for n, p in predictions.items()},
             **{f"pending_{n}": np.asarray(p, bool)[order] for n, p in pending.items()})
    sec._atomic_write_restricted(path, buffer.getvalue())

def _detection_line(gray, p_marks):
    """Chỉ các trường được liệt kê: không định danh, không số đo của ảnh hay của ô (OD-11)."""
    return {"evaluation_label": privacy.EVALUATION_LABEL,
            "legal_label": assign_legal_label(None).legal_label,     # không suy từ nhãn kỹ thuật
            "business_status": "PENDING_REVIEW",
            "detections": [{**{name: getattr(r, name) for name in DETECTION_FIELDS},
                            "status_reason": r.detail.get("status_reason")}
                           for r in ballot_detections(gray, p_marks)]}

def _preflight():
    """A01, A02: kiểm tra nguồn dữ liệu, khóa và mọi đường dẫn trước khi đọc hoặc ghi dữ liệu. Trả về results_dir."""
    privacy.check_synthetic_only_policy(CFG["data"].get("origin"))      # không khai báo cũng bị từ chối
    sec.require_env_key()
    results_dir = sec.assert_outside_git_worktree(abspath(CFG["results_dir"]))
    processed = sec.assert_outside_git_worktree(abspath(CFG["data"]["processed_npz"]))
    for name in ("runs", "cache"):          # có thể là symlink trỏ vào repo
        sec.assert_outside_git_worktree(os.path.join(results_dir, name))
    labels_csv, raw_dir = abspath(CFG["data"]["labels_csv"]), abspath(CFG["data"]["raw_dir"])
    if not os.path.isfile(labels_csv) or not os.path.getsize(labels_csv):
        raise FileNotFoundError(f"Không tìm thấy manifest dữ liệu: {abspath(CFG['data']['labels_csv'])}. "
                                "Phase 1 không tự động sinh/thay đổi dataset.")
    if not os.path.isdir(raw_dir) or not os.listdir(raw_dir):
        raise FileNotFoundError(f"Thư mục ảnh không có hoặc rỗng: {raw_dir}")
    for path in (results_dir, os.path.dirname(processed)):
        if os.path.isdir(path):
            sec.ensure_private_dir(path)        # từ chối trước khi tạo bất kỳ thư mục nào
    secrets_dir = sec.resolve_secrets_dir()
    results_dir = sec.ensure_private_dir(results_dir)
    for folder in (results_dir, secrets_dir):
        _require_hard_links(folder)
    return results_dir

def _require_hard_links(folder):
    """hashchain.json và kho mở cam kết được ghi bằng hard link: báo trước khi huấn luyện, không phải sau."""
    probe = os.path.join(folder, f".hardlink-probe-{secrets.token_hex(8)}")
    try:
        with open(probe, "xb") as f:
            f.write(secrets.token_bytes(16))
        os.link(probe, probe + ".link")
    except OSError as e:
        raise sec.SecretPathError(f"Không tạo được hard link trong {folder} ({type(e).__name__}): thiếu quyền ghi, "
                                  "hoặc hệ thống file không có hard link.") from e
    finally:
        for path in (probe, probe + ".link"):
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)

@contextlib.contextmanager
def _private_umask():
    """Mọi file và thư mục do pipeline tạo có quyền 0600/0700 ngay khi tạo."""
    old = os.umask(0o077)
    try:
        yield
    finally:
        os.umask(old)

@contextlib.contextmanager
def _private_tmp(run_dir):
    """File tạm của pipeline và joblib nằm trong run_dir, bị xóa khi kết thúc."""
    path = os.path.join(run_dir, "tmp")
    os.mkdir(path)
    names = ("TMPDIR", "JOBLIB_TEMP_FOLDER")
    old_env, old_tempdir = {name: os.environ.get(name) for name in names}, tempfile.tempdir
    os.environ.update(dict.fromkeys(names, path))
    tempfile.tempdir = path
    try:
        yield
    finally:
        tempfile.tempdir = old_tempdir
        for name, value in old_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        shutil.rmtree(path, ignore_errors=True)

@contextlib.contextmanager
def _deterministic():
    """Bật thuật toán tất định của torch trong một run, rồi trả lại trạng thái cũ."""
    name = "CUBLAS_WORKSPACE_CONFIG"
    old_env = os.environ.get(name)
    old_mode, old_warn = torch.are_deterministic_algorithms_enabled(), torch.is_deterministic_algorithms_warn_only_enabled()
    os.environ.setdefault(name, ":4096:8")
    try:
        torch.use_deterministic_algorithms(True)
        yield
    finally:
        torch.use_deterministic_algorithms(old_mode, warn_only=old_warn)
        if old_env is None:
            os.environ.pop(name, None)

def main():
    _require_pipeline_authorization()
    with _private_umask():
        results_dir = _preflight()
        mf.check_registry_anchor(results_dir)       # trước khi ghi bất cứ thứ gì của run này
        run_id = mf.new_run_id()
        run_dir = mf.create_run_dir(results_dir, run_id)
        with _private_tmp(run_dir), mf.tee_log(os.path.join(run_dir, "log.txt")), _deterministic():
            try:
                print(f"[run] {run_id} → {run_dir}\n[run] {privacy.EVALUATION_LABEL}\n[run] thiết bị: {DEVICE}", flush=True)
                _run(run_id, run_dir, results_dir)
            except BaseException as error:
                _log_traceback(error)
                raise

def _run(run_id, run_dir, results_dir):
    labels = CFG["labels"]
    labels_path = abspath(CFG["data"]["labels_csv"])
    raw_dir = abspath(CFG["data"]["raw_dir"])
    models_dir = os.path.join(run_dir, "models")
    cache_dir = os.path.join(results_dir, "cache")
    os.makedirs(models_dir)
    started = _utc()
    git = mf.git_info()
    # A-016, OD-12: đăng ký lượt đọc Test trước khi đọc dữ liệu, nên run lỗi vẫn để lại dấu vết.
    registered = mf.register_test_read(results_dir, run_id, git["git_commit"])

    if not git["git_commit"]:
        print("CẢNH BÁO: không đọc được commit Git, nên run không ghi nó được sinh từ mã nào "
              "(ảnh Docker không có git).", flush=True)

    with _stage("tiền xử lý"):
        source_key = dataset_key()
        data = load_dataset()
    seed = int(CFG.get("cache", {}).get("seed", 42))
    idx = split_train_val(data, seed=seed)
    tr, va, te = idx["train"], idx["val"], idx["test"]
    X, F, C, M, y = data["X"], data["F"], data["C"], data["M"], data["y"]
    files, groups = data["files"], data["groups"]
    try:
        with open(labels_path, encoding="utf-8") as stream:
            n_strays = {row["file"]: int(row["n_strays"]) for row in csv.DictReader(stream)}
        has_stray = np.array([n_strays[str(name)] > 0 for name in files])
    except (KeyError, TypeError, ValueError):            # lỗi gốc in giá trị ô hoặc tên file
        raise ValueError("Cột n_strays của manifest thiếu, thiếu dòng hoặc không phải số nguyên") from None
    print(f"train={len(tr)} val={len(va)} observed_test={len(te)} | leakage={idx['meta']['leakage_check']}")
    metrics = {"evaluation_label": privacy.EVALUATION_LABEL, "validation_split": idx["meta"],
               "test_partition_role": "OBSERVED_TEST_DESCRIPTIVE_ONLY",
               "rule_status": {"status": RULE_STATUS, "owner": RULE_OWNER}}
    expected_rows = {"tr": len(tr), "va": len(va), "te": len(te)}

    with _stage("baseline và C4.5 đối chứng"):
        baselines = train_baselines(F[tr], y[tr])
        c45_manual = train_c45(F[tr], y[tr], F[va], y[va], save=False)
    with _stage("CNN toàn ảnh"):
        cnn_full = train_cnn(X[tr], y[tr], X[va], y[va], cfg={"save_path": os.path.join(models_dir, "cnn_best.pt"),
                             "history_path": os.path.join(run_dir, "cnn_history.json")}, seed=seed)

    # CNN theo ô: ensemble các mô hình fold, để val/test cùng phân phối với OOF của train.
    folds = int(CFG["mark_cnn"].get("folds", 5))
    computed = set()        # ensemble được huấn luyện trong chính run này, không lấy từ cache
    def compute_marks():
        computed.add("mark")
        p_tr, models = oof_mark_probs(C[tr], M[tr], groups=groups[tr], strat=y[tr], k=folds, seed=seed,
                                      return_models=True)
        return {"tr": p_tr, "va": predict_marks_ensemble(models, C[va]),
                "te": predict_marks_ensemble(models, C[te])}, models
    mark_inputs = {
        "C_train": C[tr], "M_train": M[tr], "groups_train": groups[tr], "labels_train": y[tr],
        "C_val": C[va], "C_test": C[te], "files": files, "split": data["split"],
        # Đổi mã huấn luyện hoặc mã chia fold thì cache cũng hết hiệu lực.
        "train_code": np.asarray([_file_sha256(abspath(f"src/{name}.py")) for name in ("train_cnn", "decision")]),
    }
    with _stage("ensemble CNN theo ô"):
        marks, mark_ckpt = _cached_ensemble(cache_dir, "mark", mark_inputs, dict(CFG["mark_cnn"], device=DEVICE), seed, folds,
                                            expected_rows, compute_marks)
    p_marks_tr, p_marks_va, p_marks_te = marks["tr"], marks["va"], marks["te"]
    shutil.copyfile(mark_ckpt, os.path.join(models_dir, "mark_cnn.pt"))

    # CNN phát hiện dấu ngoài ô. n_strays chỉ làm nhãn huấn luyện, không làm đặc trưng.
    stray_folds = int(CFG["stray_cnn"]["folds"])
    with _stage("ensemble CNN dấu ngoài ô"):
        XS_tr = load_inputs(files[tr], raw_dir)        # một lần, cho ensemble cuối và các fold ngoài
        def compute_stray():
            computed.add("stray")
            s_tr_, models = oof_stray(XS_tr, has_stray[tr].astype(int), groups[tr], seed=seed, k=stray_folds)
            return {"tr": s_tr_[:, None], "va": predict_ensemble(models, load_inputs(files[va], raw_dir))[:, None],
                    "te": predict_ensemble(models, load_inputs(files[te], raw_dir))[:, None]}, models
        stray_inputs = {"source": np.asarray(source_key), "split": data["split"], "train": tr, "val": va, "test": te,
                        "has_stray": has_stray,
                        "train_code": np.asarray([_file_sha256(abspath(f"src/{name}.py")) for name in ("stray_cnn", "decision")])}
        stray_cfg = {"epochs": CFG["stray_cnn"]["epochs"], "device": DEVICE}
        stray, stray_ckpt = _cached_ensemble(cache_dir, "stray", stray_inputs, stray_cfg, seed, stray_folds,
                                             expected_rows, compute_stray)
    s_tr, s_te = stray["tr"][:, 0], stray["te"][:, 0]
    shutil.copyfile(stray_ckpt, os.path.join(models_dir, "stray_cnn.pt"))

    H_tr = hybrid_features(F[tr], p_marks_tr)
    H_va = hybrid_features(F[va], p_marks_va)
    H_te = hybrid_features(F[te], p_marks_te)

    # Không cache cho fold ngoài: cache sai sẽ làm rò dòng held; đổi lại, run bị ngắt thì làm lại từ đầu.
    outer = itertools.count(1)
    def stage1(train_idx, held_idx):
        with _stage(f"fold ngoài {next(outer)}"):
            rows = tr[train_idx]
            p_fit, mark_models = oof_mark_probs(C[rows], M[rows], groups=groups[rows], strat=y[rows], k=folds, seed=seed,
                                                return_models=True)
            s_fit, stray_models = oof_stray(XS_tr[train_idx], has_stray[rows].astype(int), groups[rows], seed=seed,
                                            k=stray_folds)
            return (p_fit, predict_marks_ensemble(mark_models, C[tr[held_idx]]),
                    s_fit, predict_ensemble(stray_models, XS_tr[held_idx]))

    with _stage("chọn cấu hình"):
        nested = nested_group_oof(F[tr], y[tr], groups[tr], has_stray[tr], stage1, seed=seed)
        # c45_manual trên đúng các fold ngoài đó, tham số cố định của config: mọi dòng được dự đoán một lần.
        manual_oof = oof_c45(F[tr], y[tr], groups[tr], {k: CFG["c45"][k] for k in ("min_leaf", "cf")}, seed=seed,
                             splits=nested["splits"])[0].argmax(1)
        best = select_final(H_tr, y[tr], groups[tr], p_marks_tr, s_tr, has_stray[tr], seed=seed)   # khóa trước Test
    # Từ đây mới được đọc nhãn Test.
    test_preds = {}
    for name, model in baselines.items():
        test_preds[name] = model.predict(F[te])
        metrics[f"baseline_{name}"] = summarize(f"Baseline {name}", y[te], test_preds[name])
    test_preds["c45_manual"] = c45_manual.predict(F[te])
    metrics["c45_manual"] = summarize("C4.5 (đặc trưng thủ công)", y[te], test_preds["c45_manual"])
    test_preds["ballot_cnn"], _ = predict_cnn(cnn_full, X[te])
    metrics["cnn_full_image"] = summarize("CNN toàn ảnh", y[te], test_preds["ballot_cnn"])
    metrics["mark_cnn_box_accuracy_observed_test"] = round(float(((p_marks_te > 0.5).astype(int) == M[te]).mean()), 4)
    flag_tr, flag_te = s_tr >= best["tau_stray"], s_te >= best["tau_stray"]
    invalid_labels = CFG["decision"]["invalid_labels"]

    proba_oof, leaf_oof = oof_c45(H_tr, y[tr], groups[tr], {"min_leaf": best["min_leaf"], "cf": best["cf"]},
                                seed=seed)
    cc_oof, cd_oof = confidences(p_marks_tr, proba_oof)
    pred_oof = proba_oof.argmax(1)
    pend_oof = is_pending(cc_oof, cd_oof, best["tau_cnn"], best["tau_c45"],
                          leaf_n=leaf_oof, leaf_min_n=best["leaf_min_n"],
                          extra=flag_tr | review_by_mark_count(pred_oof, p_marks_tr))
    if screening_report(y[tr], pred_oof, pend_oof, invalid_labels=invalid_labels) != best["oof"]:
        raise RuntimeError("OOF tái tính không khớp báo cáo lưới: dừng, không ghi kết quả")

    hybrid = train_c45(H_tr, y[tr], H_va, y[va], feature_names=HYBRID_NAMES, tag="hybrid_c45",
                       hp={"min_leaf": best["min_leaf"], "cf": best["cf"]}, model_dir=models_dir)
    pred_h, p_h = hybrid.predict(H_te), hybrid.predict_proba(H_te)
    metrics["hybrid_cnn_c45_observed_test"] = summarize("MÔ HÌNH LAI — Observed Test", y[te], pred_h)
    cc_te, cd_te = confidences(p_marks_te, p_h)
    pend_te = is_pending(cc_te, cd_te, best["tau_cnn"], best["tau_c45"],
                         leaf_n=hybrid.leaf_size(H_te), leaf_min_n=best["leaf_min_n"],
                         extra=flag_te | review_by_mark_count(pred_h, p_marks_te))
    sel = screening_report(y[te], pred_h, pend_te, invalid_labels=invalid_labels)
    sel.update(tau_cnn=best["tau_cnn"], tau_c45=best["tau_c45"], leaf_min_n=best["leaf_min_n"],
               tau_stray=best["tau_stray"], recall_target=best["recall_target"],
               min_leaf=best["min_leaf"], cf=best["cf"], threshold_source="OOF_TRAIN_ONLY",
               evaluation_partition="OBSERVED_TEST_DESCRIPTIVE_ONLY", acceptance_status="NOT_AN_ACCEPTANCE_RESULT")
    metrics["hybrid_selective_observed_test"] = sel
    # predict.py chỉ đọc file này: ngưỡng chọn trên OOF Train, không lẫn với số liệu Observed Test.
    mf.write_exclusive(os.path.join(run_dir, "thresholds.json"), _dump(
        {**{k: sel[k] for k in ("tau_cnn", "tau_c45", "leaf_min_n", "tau_stray", "threshold_source")},
         "limits": limits_status(best["oof"])}))       # predict.py cảnh báo khi không đạt
    metrics["nested_outer_estimate"] = {
        "description": "estimate of the selection procedure (outer folds), not of the deployed model",
        "report": nested["report"], "limits": limits_status(nested["report"])}
    metrics["nested_outer_folds"] = [
        dict({k: v for k, v in fold.items() if k != "inner_oof"}, limits=limits_status(fold["inner_oof"]))
        for fold in nested["folds"]]
    metrics["final_selection_used_for_selection_not_an_estimate"] = {
        "use": SELECTION_ONLY, "report": best["oof"], "limits": limits_status(best["oof"]),
        **{k: best[k] for k in ("min_leaf", "cf", "leaf_min_n", "tau_cnn", "tau_c45", "tau_stray", "recall_target")}}
    metrics["invalid_to_valid_outer_oof"] = dict(
        invalid_to_valid_report(y[tr], nested["pred"], nested["pending"], invalid_labels),
        note="Clopper–Pearson bound assumes independent rows; rows share groups and folds use different models")
    metrics["invalid_to_valid_oof"] = dict(invalid_to_valid_report(y[tr], pred_oof, pend_oof, invalid_labels),
                                           use=SELECTION_ONLY)
    metrics["invalid_to_valid_observed_test"] = invalid_to_valid_report(y[te], pred_h, pend_te, invalid_labels)
    metrics["blank_outer_oof"] = blank_report(y[tr], nested["pred"], nested["pending"], invalid_labels)
    metrics["blank_final_selection_oof"] = dict(blank_report(y[tr], pred_oof, pend_oof, invalid_labels),
                                                use=SELECTION_ONLY)
    metrics["blank_observed_test"] = blank_report(y[te], pred_h, pend_te, invalid_labels)
    metrics["mark_cnn_box_train_oof"] = mark_box_report(M[tr], p_marks_tr)
    metrics["mark_cnn_box_observed_test"] = mark_box_report(M[te], p_marks_te)
    # D-18b (B): run vẫn hoàn tất khi trượt giới hạn, nhưng phải nói rõ.
    print(f"[D-18] lựa chọn cuối ({SELECTION_ONLY}): {limits_status(best['oof'])['text']}")
    print(f"[D-18] ước lượng gộp fold ngoài: {limits_status(nested['report'])['text']}")
    missing = sum(not fold["limits"]["met"] for fold in metrics["nested_outer_folds"])
    print(f"[D-18] số fold ngoài chọn cấu hình trượt giới hạn: {missing}/{len(nested['folds'])}")
    print(f"[Observed Test — descriptive only] {sel}")

    status_te = ["PENDING_REVIEW" if pend_te[k] else "AUTO_CLASSIFIED" for k in range(len(te))]
    # A02: không cột tên file; mỗi file theo bản ghi có một thứ tự ngẫu nhiên riêng.
    mf.write_exclusive(os.path.join(run_dir, "predictions.csv"), _csv_text(
        ["true", "pred", "confidence", "status", "partition_role", "evaluation_label"], privacy.shuffled(
            [labels[y[i]], labels[pred_h[k]], round(float(p_h[k].max()), 4), status_te[k], "OBSERVED_TEST",
             privacy.EVALUATION_LABEL]
            for k, i in enumerate(te))))
    mf.write_exclusive(os.path.join(run_dir, "oof_predictions.csv"), _csv_text(
        ["true", "pred", "pending", "conf_cnn", "conf_c45", "leaf_n", "stray_flag", "evaluation_label"], privacy.shuffled(
            [labels[y[i]], labels[pred_oof[k]], bool(pend_oof[k]), round(float(cc_oof[k]), 4),
             round(float(cd_oof[k]), 4), int(leaf_oof[k]), bool(flag_tr[k]), privacy.EVALUATION_LABEL]
            for k, i in enumerate(tr))))
    _write_label_arrays(os.path.join(run_dir, "ablation_outer_oof.npz"), "TRAIN_NESTED_OUTER_OOF", y[tr], groups[tr],
                        {"hybrid": nested["pred"], "c45_manual": manual_oof}, {"hybrid": nested["pending"]})
    _write_label_arrays(os.path.join(run_dir, "ablation_observed_test.npz"), "OBSERVED_TEST_DESCRIPTIVE_ONLY",
                        y[te], groups[te], {"hybrid": pred_h, **test_preds}, {"hybrid": pend_te})
    mf.write_exclusive(os.path.join(run_dir, "detections.jsonl"), "".join(
        json.dumps(line, ensure_ascii=False) + "\n" for line in privacy.shuffled(
            _detection_line(read_gray(image_path(raw_dir, str(files[i]))), p_marks_te[k])
            for k, i in enumerate(te))))

    chain = HashChain(difficulty=CFG["hashchain"]["difficulty"])
    chain.add_record({"type": "model_anchor", "evaluation_label": privacy.EVALUATION_LABEL,
                      **{f"{n}_sha256": sha256_file(os.path.join(models_dir, f))
                         for n, f in (("hybrid_c45", "hybrid_c45.json"), ("mark_cnn", "mark_cnn.pt"),
                                      ("stray_cnn", "stray_cnn.pt"))},
                      "manifest_sha256": sha256_file(labels_path)})
    image_sha = [sha256_file(image_path(raw_dir, str(files[i]))) for i in te]
    pred_label = ["PENDING_REVIEW" if pend_te[k] else labels[pred_h[k]] for k in range(len(te))]
    # WP-01, A02: pseudoID thay cho tên file; không tạo ánh xạ tên file <-> pseudo_id.
    entries, commits = [], []
    for k in range(len(te)):
        pid, salt, conf = cm.new_pseudo_id(), cm.new_salt(), cm.format_conf(round(float(p_h[k].max()), 4))
        commits.append(cm.commit_hash(salt, pid, pred_label[k], conf, image_sha[k]))
        entries.append({"pseudo_id": pid, "salt": salt.hex(), "pred": pred_label[k], "conf": conf,
                        "image_sha256": image_sha[k]})
    batch = fi.build_fabric_batch(commits)       # I01a: refs, gốc Merkle và batch_id theo thứ tự cam kết
    for c_hex in privacy.shuffled(commits):      # thứ tự riêng, khác fabric_batch.json và khác đầu vào
        chain.add_ballot_commitment(commit=c_hex, batch_id=batch["batch_id"])
    # Kiểm toán quyền riêng tư trước khi ghi artifact công khai.
    privacy.audit_run_privacy(batch, [b.to_dict() for b in chain.blocks],
                              known_filenames=[str(files[i]) for i in te])
    # Kho mở cam kết nằm ngoài run_dir và ngoài git work tree; manifest chỉ ghi SHA-256 của bản mã.
    store_sha256 = opstore.write_store(entries, run_id, sec.resolve_secrets_dir())
    mf.write_exclusive(os.path.join(run_dir, "fabric_batch.json"), _dump(batch))
    chain_path = os.path.join(run_dir, "hashchain.json")
    chain.save(chain_path)
    print(f"[blockchain] {len(chain.blocks)} block | valid={chain.verify()} → {chain_path}")

    log_path = os.path.join(results_dir, mf.METRICS_LOG)
    log_run({"run_id": run_id, "evaluation_label": privacy.EVALUATION_LABEL,
             "c45_manual_acc_observed_test": metrics["c45_manual"]["accuracy"],
             "cnn_full_acc_observed_test": metrics["cnn_full_image"]["accuracy"],
             "hybrid_acc_oof": round(float((pred_oof == y[tr]).mean()), 4), "hybrid_acc_oof_use": SELECTION_ONLY,
             "hybrid_acc_observed_test": metrics["hybrid_cnn_c45_observed_test"]["accuracy"],
             "coverage_observed_test": sel["coverage"]}, log_path)
    check_drift(log_path, key="hybrid_acc_oof")
    print(f"hybrid_acc_oof: {SELECTION_ONLY}")
    mf.write_exclusive(os.path.join(run_dir, "metrics.json"), _dump(metrics))

    names = ["predictions.csv", "oof_predictions.csv", "detections.jsonl", "fabric_batch.json", "hashchain.json",
             "metrics.json", "thresholds.json",
             "models/hybrid_c45.json", "models/mark_cnn.pt", "models/stray_cnn.pt", "models/cnn_best.pt",
             "ablation_outer_oof.npz", "ablation_observed_test.npz", "cnn_history.json"]
    paths = {name: os.path.join(run_dir, name) for name in names}
    paths = {name: path for name, path in paths.items() if os.path.exists(path)}
    mf.lock_artifacts(paths.values())
    mf.check_registries_before_anchor(results_dir, registered)
    mf.write_manifest(run_dir, {
        "run_id": run_id, "started_utc": started, "finished_utc": _utc(), "git": git,
        "config_sha256": mf.config_sha256(), "source_key": source_key, "seed": seed,
        "library_versions": mf.lib_versions(LIBS), "locked": True,
        "test_observed": {"registry_entries_before_run": len(registered) - 1, "independent": False},
        "compute": {"device": DEVICE, "deterministic": torch.are_deterministic_algorithms_enabled(),
                    "cuda_version": torch.version.cuda, "num_threads": torch.get_num_threads(),
                    # "deterministic" chỉ nói về run này, không nói về run đã tạo ra cache.
                    "mark_ensemble_from_cache": "mark" not in computed,
                    "stray_ensemble_from_cache": "stray" not in computed},
        "registry_anchor": mf.registry_anchor(results_dir),
        "data_origin": CFG["data"]["origin"], "evaluation_label": privacy.EVALUATION_LABEL,
        "opening_store_sha256": store_sha256,
        "artifacts": {name: mf.file_sha256(path) for name, path in paths.items()},
    })
    mf.write_latest(results_dir, run_id)
    print("PIPELINE HOÀN TẤT. Observed Test chỉ có giá trị mô tả; không phải Independent Test. "
          f"Nhãn kết quả: {privacy.EVALUATION_LABEL}.")

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):     # Windows: output chuyển hướng không mặc định là UTF-8
        if hasattr(stream, "reconfigure"):     # None (pythonw) hoặc luồng thay thế (IDLE)
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    main()
