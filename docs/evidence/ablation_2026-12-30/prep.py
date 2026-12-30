"""Đọc Train của run: đặc trưng, nhãn, nhóm, cờ ảnh, xác suất OOF của mạng. Không ghi vào thư mục của PM."""
import json, os, sys
import numpy as np
T, H = sys.argv[1], os.path.expanduser("~"); X = T + "/code/modules/ballot-validation-ai"; sys.path[:0] = [X, X + "/src"]; os.chdir(X)
from config import CFG
d = H + "/electoral-system/modules/ballot-validation-ai/data"
CFG["data"].update(raw_dir=d + "/raw", labels_csv=d + "/labels/all.csv", boxes_json=d + "/labels/boxes.json", processed_npz=T + "/proc.npz")
import preprocess as PP, stray_rule as S
assert json.load(open(d + "/metadata/rules.json"))["seed"] == 20261231
q = PP.load_dataset(); tr = PP.split_train_val(q, seed=42)["train"]
R = H + "/electoral-local/results"; run = R + "/runs/20261230T062111Z-3bee0906"
tpl = S.load_template(open(run + "/models/stray_template.npz", "rb").read())
fl = S.stray_flags(q["files"][tr], d + "/raw", json.load(open(d + "/labels/boxes.json")), tpl, rows=tr)
P = np.load(R + "/cache/mark_probs.npz")["tr"].reshape(len(tr), 5, 3)
o = np.load(run + "/ablation_outer_oof.npz")
assert np.array_equal(np.bincount(o["y_true"]), np.bincount(q["y"][tr])) and len(set(o["groups"])) == len(set(q["groups"][tr]))
np.savez(T + "/train.npz", F=q["F"][tr], y=q["y"][tr], g=q["groups"][tr].astype(str), flag=fl, P=P)
print("train", len(tr), "box type accuracy", round(float((P.argmax(2) == q["M"][tr]).mean()), 4), "flags", fl.sum(0))
