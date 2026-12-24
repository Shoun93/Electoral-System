"""
BIẾN THỂ của C4.5 (Quinlan, 1993) bằng numpy, KHÔNG phải C4.5 Release 8 — không dùng CART/Gini.
  * Tiêu chí chọn thuộc tính: GAIN RATIO = Gain / SplitInfo, chỉ xét thuộc tính có Gain ≥ Gain trung bình
  * Thuộc tính liên tục: tách nhị phân theo ngưỡng giữa hai giá trị liền kề
  * Dừng: nút thuần, đạt max_depth, hoặc một nhánh có ít hơn min_leaf mẫu
  * Cắt tỉa: PESSIMISTIC ERROR PRUNING với độ tin cậy cf (công thức U_CF của C4.5)
  * Giải thích: xuất luật IF-THEN từ mỗi lá (export_rules)
Lưu ý: C4.5 gốc tách đa nhánh cho thuộc tính rời rạc; ở đây các đặc trưng đều liên tục nên dùng tách nhị phân.
Khác biệt so với Release 8:
  * Gain trung bình được tính trên mọi ngưỡng của mọi thuộc tính
  * Ngưỡng cũng được chọn bằng gain ratio
  * Không hiệu chỉnh log2(N-1)/|D| cho thuộc tính liên tục
  * Cắt tỉa chỉ thay cây con bằng lá, không nâng cây con (subtree raising)
"""
import math
from statistics import NormalDist

import numpy as np

MAX_DEPTH_LIMIT = 64        # chặn đệ quy khi đọc file mô hình
_MODEL_KEYS = {"max_depth", "min_leaf", "cf", "feature_names", "class_names", "tree"}
_LEAF_KEYS = {"counts", "n", "pred"}
_SPLIT_KEYS = _LEAF_KEYS | {"feature", "threshold", "left", "right"}


def _need(ok):
    if not ok:                                  # không nêu giá trị trong lỗi
        raise ValueError("invalid C4.5 model")


def _entropy_rows(C):
    """Entropy (bit) cho từng hàng của ma trận đếm C (shape m×K)."""
    n = C.sum(axis=1, keepdims=True)
    p = np.divide(C, n, out=np.zeros_like(C, dtype=float), where=n > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        term = np.where(p > 0, p * np.log2(np.where(p > 0, p, 1)), 0.0)
    return -term.sum(axis=1)


def pessimistic_errors(N, E, cf):
    """Số lỗi ước lượng trên trường hợp xấu nhất với độ tin cậy (1-cf): N × U_CF(E, N)."""
    if N <= 0:
        return 0.0
    z = NormalDist().inv_cdf(1 - cf)
    f = E / N
    rad = max(f / N - f * f / N + z * z / (4 * N * N), 0.0)
    u = (f + z * z / (2 * N) + z * math.sqrt(rad)) / (1 + z * z / N)
    return N * u


def _best_split(X, y, K, min_leaf):
    """Trả về (gain, gain_ratio, feature, threshold) tốt nhất theo tiêu chí C4.5, hoặc None."""
    n = len(y)
    parent = np.bincount(y, minlength=K)
    H0 = _entropy_rows(parent[None, :])[0]
    onehot = np.eye(K)[y]
    cands = []                                   # (gain, ratio, feature, threshold)
    for f in range(X.shape[1]):
        order = np.argsort(X[:, f], kind="stable")
        xs = X[order, f]
        cut = np.where(xs[1:] > xs[:-1])[0]     # tách sau vị trí i nếu giá trị đổi
        if cut.size == 0:
            continue
        cum = np.cumsum(onehot[order], axis=0)
        left = cum[cut]
        right = parent[None, :] - left
        nl, nr = left.sum(1), right.sum(1)
        ok = (nl >= min_leaf) & (nr >= min_leaf)
        if not ok.any():
            continue
        left, right, nl, nr, cut = left[ok], right[ok], nl[ok], nr[ok], cut[ok]
        Hl, Hr = _entropy_rows(left), _entropy_rows(right)
        gain = H0 - (nl * Hl + nr * Hr) / n
        p = nl / n
        split_info = -(p * np.log2(p) + (1 - p) * np.log2(1 - p))
        ratio = gain / split_info
        thr = (xs[cut] + xs[cut + 1]) / 2
        for g, r, t in zip(gain, ratio, thr):
            cands.append((float(g), float(r), f, float(t)))
    if not cands:
        return None
    avg_gain = np.mean([c[0] for c in cands])
    eligible = [c for c in cands if c[0] >= avg_gain - 1e-12]   # quy tắc C4.5: gain ≥ trung bình
    return max(eligible, key=lambda c: c[1])


class C45Classifier:
    def __init__(self, max_depth=6, min_leaf=5, cf=0.25):
        self.max_depth, self.min_leaf, self.cf = max_depth, min_leaf, cf
        self.tree_ = None
        self.feature_names_ = None
        self.class_names_ = None
        self.n_classes_ = None

    # ---------------- lưu và đọc (JSON, không chạy mã) ----------------
    def to_dict(self):
        def node_dict(node):
            d = {"counts": [int(c) for c in node["counts"]], "n": int(node["n"]), "pred": int(node["pred"])}
            if not node["leaf"]:
                d.update(feature=int(node["feature"]), threshold=float(node["threshold"]),
                         left=node_dict(node["left"]), right=node_dict(node["right"]))
            return d

        return {"max_depth": int(self.max_depth), "min_leaf": int(self.min_leaf), "cf": float(self.cf),
                "feature_names": list(self.feature_names_), "class_names": list(self.class_names_),
                "tree": node_dict(self.tree_)}

    @classmethod
    def from_dict(cls, data):
        """Ngược của to_dict. File là dữ liệu không tin cậy: sai bất cứ điều gì thì ValueError."""
        _need(type(data) is dict and set(data) == _MODEL_KEYS)
        max_depth, min_leaf, cf = data["max_depth"], data["min_leaf"], data["cf"]
        _need(type(max_depth) is int and 0 <= max_depth <= MAX_DEPTH_LIMIT)
        _need(type(min_leaf) is int and min_leaf >= 0)
        _need(type(cf) is float and 0 < cf < 1)
        for names in (data["feature_names"], data["class_names"]):
            _need(type(names) is list and names and all(type(name) is str for name in names))
        n_features, n_classes = len(data["feature_names"]), len(data["class_names"])

        def node_from(d, depth):
            _need(type(d) is dict and set(d) in (_LEAF_KEYS, _SPLIT_KEYS))
            counts, n, pred = d["counts"], d["n"], d["pred"]
            _need(type(counts) is list and len(counts) == n_classes)
            _need(all(type(c) is int and 0 <= c < 2 ** 53 for c in counts))
            _need(type(n) is int and n == sum(counts))
            _need(type(pred) is int and pred == counts.index(max(counts)))     # như argmax
            node = {"leaf": "feature" not in d, "counts": np.array(counts, dtype=np.int64), "n": n, "pred": pred}
            if not node["leaf"]:
                feature, threshold = d["feature"], d["threshold"]
                _need(depth < max_depth)
                _need(type(feature) is int and 0 <= feature < n_features)
                _need(type(threshold) is float and math.isfinite(threshold))
                node.update(feature=feature, threshold=threshold,
                            left=node_from(d["left"], depth + 1), right=node_from(d["right"], depth + 1))
            return node

        clf = cls(max_depth=max_depth, min_leaf=min_leaf, cf=cf)
        clf.feature_names_, clf.class_names_ = list(data["feature_names"]), list(data["class_names"])
        clf.n_classes_ = n_classes
        clf.tree_ = node_from(data["tree"], 0)
        return clf

    # ---------------- huấn luyện ----------------
    def fit(self, X, y, feature_names=None, class_names=None):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=int)
        self.n_classes_ = len(class_names) if class_names is not None else int(y.max()) + 1
        self.feature_names_ = list(feature_names) if feature_names is not None \
            else [f"x{i}" for i in range(X.shape[1])]
        self.class_names_ = list(class_names) if class_names is not None \
            else [str(i) for i in range(self.n_classes_)]
        self.tree_ = self._build(X, y, 0)
        self._prune(self.tree_)
        return self

    def _leaf(self, y):
        counts = np.bincount(y, minlength=self.n_classes_)
        return {"leaf": True, "counts": counts, "n": int(len(y)), "pred": int(counts.argmax())}

    def _build(self, X, y, depth):
        node = self._leaf(y)
        if len(np.unique(y)) == 1 or depth >= self.max_depth or len(y) < 2 * self.min_leaf:
            return node
        best = _best_split(X, y, self.n_classes_, self.min_leaf)
        if best is None:
            return node
        _, _, f, thr = best
        mask = X[:, f] <= thr
        node.update(leaf=False, feature=f, threshold=thr)
        node["left"] = self._build(X[mask], y[mask], depth + 1)
        node["right"] = self._build(X[~mask], y[~mask], depth + 1)
        return node

    def _leaf_estimate(self, node):
        E = node["n"] - node["counts"][node["pred"]]
        return pessimistic_errors(node["n"], E, self.cf)

    def _prune(self, node):
        """Bottom-up: thay cây con bằng lá nếu lỗi ước lượng của lá không lớn hơn. Trả về lỗi ước lượng."""
        if node["leaf"]:
            return self._leaf_estimate(node)
        sub = self._prune(node["left"]) + self._prune(node["right"])
        leaf_err = self._leaf_estimate(node)
        if leaf_err <= sub + 1e-9:
            for k in ("left", "right", "feature", "threshold"):
                node.pop(k, None)
            node["leaf"] = True
            return leaf_err
        return sub

    # ---------------- suy luận ----------------
    def _route(self, x):
        node = self.tree_
        while not node["leaf"]:
            node = node["left"] if x[node["feature"]] <= node["threshold"] else node["right"]
        return node

    def predict_proba(self, X):
        X = np.asarray(X, dtype=float)
        out = np.zeros((len(X), self.n_classes_))
        for i, x in enumerate(X):
            c = self._route(x)["counts"].astype(float)
            out[i] = c / c.sum() if c.sum() > 0 else 1.0 / self.n_classes_
        return out

    def predict(self, X):
        return self.predict_proba(X).argmax(1)

    def leaf_size(self, X):
        """Số mẫu train tại lá mà mỗi mẫu rơi vào."""
        return np.array([self._route(x)["n"] for x in np.asarray(X, dtype=float)])

    # ---------------- giải thích ----------------
    def export_rules(self):
        """Danh sách luật IF-THEN: (điều kiện, lớp dự đoán, số mẫu, số lỗi huấn luyện)."""
        rules = []

        def walk(node, conds):
            if node["leaf"]:
                E = node["n"] - node["counts"][node["pred"]]
                rules.append((" AND ".join(conds) or "TRUE", self.class_names_[node["pred"]],
                              node["n"], int(E)))
                return
            name = self.feature_names_[node["feature"]]
            t = node["threshold"]
            walk(node["left"], conds + [f"{name} ≤ {t:.4g}"])
            walk(node["right"], conds + [f"{name} > {t:.4g}"])

        walk(self.tree_, [])
        return rules

    def export_text(self):
        lines = []
        for cond, cls, n, e in self.export_rules():
            lines.append(f"IF {cond}\n    THEN {cls}  [n={n}, lỗi={e}]")
        return "\n".join(lines)
