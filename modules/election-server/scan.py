"""
Phân loại phiếu giấy đã scan, dùng ảnh MẪU PHIẾU TRỐNG của người tạo cuộc bầu cử.
Không phụ thuộc bố cục cố định: số ô (3, 5, ...) và vị trí ô lấy từ ảnh mẫu.

Các bước: dò ô trên mẫu -> căn chỉnh ảnh scan theo mẫu (ORB + phép biến đổi tương đồng)
-> lấy "mực thêm vào" = mực của phiếu trừ mực của mẫu -> đo từng ô -> luật quyết định.
Luật dựa trên quy ước của bộ sinh dữ liệu (dấu tính cho một ô khi >=90% mực nằm trong ô,
gạch xóa khi gạch chéo vượt ra ngoài góc ô). Ngưỡng mới được thử trên ảnh GIẢ LẬP (tests/synth.py),
chưa thử trên phiếu thật. Ca không chắc chắn được chuyển sang PENDING_REVIEW.
"""
import math

import cv2
import numpy as np

LABELS = ["valid", "blank", "erased", "wrong_mark", "multi_mark"]
MARK_D = 0.10          # mật độ mực trong ô để coi là có dấu
AMBIG = (0.04, 0.10)   # mật độ lưng chừng: không chắc
VOTE_RATIO = 0.90
SPECK = 30             # diện tích mực (pixel, ở khổ 1200x850) nhỏ hơn thì bỏ qua
STRAY = 120            # diện tích mực ngoài ô từ mức này là dấu sai vị trí
STRIKE_CROSS, STRIKE_RING = 0.7, 0.75


def decode(data: bytes):
    img = None
    if data:
        try:
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
        except cv2.error:
            img = None
    if img is None:
        raise ValueError("Không đọc được ảnh (chỉ hỗ trợ JPG, PNG; tệp ZIP không dùng được ở bước này).")
    if img.shape[1] != 1200:             # chuẩn hóa về bề rộng 1200 px: các ngưỡng bên dưới tính theo khổ này
        img = cv2.resize(img, (1200, max(1, round(img.shape[0] * 1200 / img.shape[1]))), interpolation=cv2.INTER_AREA)
    return img


def binarize(g):
    g = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(cv2.medianBlur(g, 3))
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return (b > 0).astype(np.uint8)


def box_candidates(tpl):
    """Mọi hình vuông có viền trên ảnh (đã bỏ khung lồng nhau)."""
    H, W = tpl.shape
    bw = cv2.adaptiveThreshold(tpl, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 10)
    cnts, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    lo, hi = 0.012 * min(H, W), 0.15 * min(H, W)
    cand = []
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        if not (lo <= w <= hi and lo <= h <= hi and 0.8 <= w / h <= 1.25):
            continue
        if cv2.contourArea(c) < 0.9 * w * h:
            continue
        ap = cv2.approxPolyDP(c, 0.04 * cv2.arcLength(c, True), True)
        if len(ap) == 4 and cv2.isContourConvex(ap):
            cand.append((x, y, x + w, y + h))
    cand.sort(key=lambda b: -(b[2] - b[0]))          # ưu tiên khung ngoài
    kept = []
    for b in cand:
        cx, cy, w = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0]
        if all(abs(cx - (k[0] + k[2]) / 2) > 0.4 * w or abs(cy - (k[1] + k[3]) / 2) > 0.4 * w for k in kept):
            kept.append(b)
    return kept


def detect_boxes(tpl, n):
    """Dò n ô vuông in sẵn trên mẫu trống. Trả về [(x1,y1,x2,y2)] từ trên xuống."""
    H, W = tpl.shape
    kept = box_candidates(tpl)
    groups = []
    for b in kept:                                    # gom theo cột
        for g in groups:
            if abs((b[0] + b[2]) / 2 - (g[0][0] + g[0][2]) / 2) <= 0.5 * (b[2] - b[0]):
                g.append(b)
                break
        else:
            groups.append([b])
    best = max(groups, key=len, default=[])
    if len(best) < n:
        raise ValueError(f"Chỉ dò được {len(best)} ô trên ảnh mẫu, cần {n}. Hãy dùng ảnh mẫu trống, rõ nét.")
    best.sort(key=lambda b: b[1])
    if len(best) > n:                                 # chọn n ô liên tiếp có khoảng cách đều nhất
        wins = [best[i:i + n] for i in range(len(best) - n + 1)]
        best = min(wins, key=lambda w: np.var(np.diff([(b[1] + b[3]) / 2 for b in w])) if n > 2 else 0)
    return [tuple(int(v) for v in b) for b in best]


def _overlap(img, bt_near, ink_total):
    """Tỉ lệ mực của mẫu được ảnh phủ lên (chỉ dùng để SO SÁNH các phép căn với nhau)."""
    return float((binarize(img) & bt_near).sum()) / max(ink_total, 1.0)


def _box_pairs(img, tpl, boxes, search=30, pad=6):
    """Cặp (tâm mảnh mẫu, tâm mảnh khớp trên ảnh). Mỗi ô có tối đa 3 mảnh: chính ô, chữ bên phải, chữ bên trái.
    So khớp mẫu bền hơn dò hình khi ảnh có nhiễu; mảnh chữ không bị dấu đánh vào ô che mất."""
    H, W = img.shape
    out = []
    for x1, y1, x2, y2 in boxes:
        for r in ((x1 - pad, y1 - pad, x2 + pad, y2 + pad), (x2 + 10, y1 - 4, x2 + 260, y2 + 4), (x1 - 260, y1 - 4, x1 - 10, y2 + 4)):
            rx1, ry1, rx2, ry2 = max(r[0], 0), max(r[1], 0), min(r[2], W), min(r[3], H)
            patch = tpl[ry1:ry2, rx1:rx2]
            if patch.shape[0] < 12 or patch.shape[1] < 12 or patch.std() < 8:
                continue
            X1, Y1 = max(rx1 - search, 0), max(ry1 - search, 0)
            win = img[Y1:min(ry2 + search, H), X1:min(rx2 + search, W)]
            if win.shape[0] <= patch.shape[0] or win.shape[1] <= patch.shape[1]:
                continue
            _, mx, _, loc = cv2.minMaxLoc(cv2.matchTemplate(win, patch, cv2.TM_CCOEFF_NORMED))
            if mx >= 0.6:
                out.append((((rx1 + rx2) / 2, (ry1 + ry2) / 2),
                            (X1 + loc[0] + (rx2 - rx1) / 2, Y1 + loc[1] + (ry2 - ry1) / 2)))
    return out


def refine_by_boxes(img, tpl, boxes):
    """Căn tinh theo chính các ô. Trả về (ảnh, đã_khớp). Không đổi gì nếu ô đã khớp trong 1,5 px."""
    pairs = _box_pairs(img, tpl, boxes)
    if len(pairs) < 3:
        return img, False
    if max(max(abs(c[0] - t[0]), abs(c[1] - t[1])) for t, c in pairs) < 1.5:
        return img, True
    M, _ = cv2.estimateAffinePartial2D(np.float32([c for _, c in pairs]), np.float32([t for t, _ in pairs]), method=cv2.LMEDS)
    if M is None or abs(math.degrees(math.atan2(M[1, 0], M[0, 0]))) > 4 or not 0.95 < math.hypot(M[0, 0], M[1, 0]) < 1.05:
        return img, False
    H, W = img.shape
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=255)
    after = _box_pairs(out, tpl, boxes)
    if len(after) >= 3 and max(max(abs(c[0] - t[0]), abs(c[1] - t[1])) for t, c in after) < 3:
        return out, True
    return img, False


def align(scan, tpl, boxes=None, info=None):
    """Đưa ảnh scan về khổ và vị trí của mẫu. Trả về (ảnh, ok, lý do).
    Thử căn bằng ORB (cả chiều nghịch), chọn phép khớp mực mẫu nhất, rồi căn tinh theo các ô."""
    H, W = tpl.shape
    info = {} if info is None else info
    if abs(scan.shape[1] / scan.shape[0] - W / H) > 0.04 * (W / H):
        return cv2.resize(scan, (W, H)), False, "Khổ giấy khác mẫu"
    s = cv2.resize(scan, (W, H), interpolation=cv2.INTER_AREA)
    bt = binarize(tpl)
    near, total = cv2.dilate(bt, np.ones((5, 5), np.uint8)), float(bt.sum())
    cands = [("khong_doi", s)]
    why = "Không đủ đặc trưng để căn chỉnh"
    orb = cv2.ORB_create(3000)
    k1, d1 = orb.detectAndCompute(tpl, None)
    k2, d2 = orb.detectAndCompute(s, None)
    if d1 is not None and d2 is not None and len(k1) >= 20 and len(k2) >= 20:
        why = "Không đủ điểm khớp với mẫu"
        m = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d2, d1), key=lambda x: x.distance)[:300]
        if len(m) >= 20:
            why = "Căn chỉnh không đáng tin"
            M, inl = cv2.estimateAffinePartial2D(np.float32([k2[x.queryIdx].pt for x in m]), np.float32([k1[x.trainIdx].pt for x in m]),
                                                 method=cv2.RANSAC, ransacReprojThreshold=3.0)
            if M is not None and int(inl.sum()) >= 15:
                info["orb_inliers"] = int(inl.sum())
                info["orb_angle"] = round(math.degrees(math.atan2(M[1, 0], M[0, 0])), 3)
                for name, T in (("orb", M), ("orb_nghich", cv2.invertAffineTransform(M))):
                    cands.append((name, cv2.warpAffine(s, T, (W, H), flags=cv2.INTER_LINEAR, borderValue=255)))
    scored = [(_overlap(img, near, total), name, img) for name, img in cands]
    _, name, img = max(scored, key=lambda t: (round(t[0], 3), {"orb": 2, "orb_nghich": 1}.get(t[1], 0)))   # hòa điểm: ưu tiên ORB
    info["scores"] = {n: round(sc, 3) for sc, n, _ in scored}
    info["chosen"] = name
    if boxes:
        img2, ok2 = refine_by_boxes(img, tpl, boxes)
        info["boxes_matched"] = ok2
        if name != "khong_doi":
            return (img2 if ok2 else img), True, ""
        if ok2:
            return img2, True, ""
        return img, False, why
    return img, name != "khong_doi", "" if name != "khong_doi" else why


def _ink(img, x, y, r=1):
    h, w = img.shape
    return bool(img[max(y - r, 0):min(y + r + 1, h), max(x - r, 0):min(x + r + 1, w)].any())


def added_ink(aligned, tpl):
    """Mực thêm vào so với mẫu (đã bỏ chữ in và viền ô của mẫu)."""
    a = (binarize(aligned) & (1 - cv2.dilate(binarize(tpl), np.ones((3, 3), np.uint8)))).astype(np.uint8)
    return cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def classify(aligned, tpl, boxes, max_choices, aligned_ok=True, why="", debug=None):
    H, W = tpl.shape
    k = (W * H) / (1200 * 850)
    added = (binarize(aligned) & (1 - cv2.dilate(binarize(tpl), np.ones((3, 3), np.uint8)))).astype(np.uint8)
    added = cv2.morphologyEx(added, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # bỏ vệt mảnh còn sót của viền mẫu
    reasons = [] if aligned_ok else [why or "Không căn chỉnh được ảnh"]
    n = len(boxes)
    # Chỉ xét vùng danh sách ứng viên: chữ khác nhau giữa các phiếu (họ tên, địa chỉ...) nằm ngoài vùng này
    rx1, ry1 = max(min(b[0] for b in boxes) - 120, 0), max(boxes[0][1] - 50, 0)
    rx2, ry2 = W - 30, min(boxes[-1][3] + 110, H)
    roi = np.zeros_like(added)
    roi[ry1:ry2, rx1:rx2] = 1
    added = added * roi
    dens = []
    for x1, y1, x2, y2 in boxes:
        p = added[y1 + 3:y2 - 3, x1 + 3:x2 - 3]
        dens.append(float(p.mean()) if p.size else 0.0)
    near = cv2.dilate(added, np.ones((5, 5), np.uint8))
    struck = set()
    for i, (x1, y1, x2, y2) in enumerate(boxes):
        if dens[i] < MARK_D:
            continue
        cov = []
        for (ax, ay), (bx, by) in [((x1, y1), (x2, y2)), ((x1, y2), (x2, y1))]:
            cov.append(np.mean([_ink(near, int(ax + (bx - ax) * t), int(ay + (by - ay) * t), 0)
                                for t in np.linspace(0.1, 0.9, 20)]))
        ring = np.mean([_ink(added, cx + dx, cy + dy, 1)
                        for cx, cy, dx, dy in [(x1, y1, -4, -4), (x2, y1, 4, -4), (x1, y2, -4, 4), (x2, y2, 4, 4)]])
        if min(cov) >= STRIKE_CROSS and ring >= STRIKE_RING:
            struck.add(i)
    votes, strays = set(), 0
    nlab, lab, cstats, _ = cv2.connectedComponentsWithStats(cv2.dilate(added, np.ones((5, 5), np.uint8)), connectivity=8)
    comps = []
    for c in range(1, nlab):
        comp = (lab == c) & (added > 0)
        area = int(comp.sum())
        if area <= SPECK * k:
            continue
        ratios = [comp[y1:y2, x1:x2].sum() / area for x1, y1, x2, y2 in boxes]
        i = int(np.argmax(ratios))
        comps.append((area, round(float(ratios[i]), 2), int(cstats[c, 0]), int(cstats[c, 1])))
        if ratios[i] >= VOTE_RATIO:
            votes.add(i)
        elif area >= STRAY * k:
            strays += 1
            if ratios[i] > 0.4 and i not in struck:
                reasons.append("Dấu nằm lưng chừng ô")
        else:
            reasons.append("Vết mực nhỏ không rõ")
    for i, d in enumerate(dens):
        if AMBIG[0] < d < AMBIG[1]:
            reasons.append("Dấu mờ")
    votes -= struck
    if len(struck) >= math.ceil(0.8 * n):
        label = "erased"
    elif strays:
        label = "wrong_mark"
    elif len(votes) > max_choices:
        label = "multi_mark"
    elif votes:
        label = "valid"
    else:
        label = "blank"
    if 0 < len(struck) < math.ceil(0.8 * n) and label != "wrong_mark":
        reasons.append("Có ô bị gạch")
    conf = 0.0 if not aligned_ok else max(0.0, min(1.0, min(abs(d - MARK_D) / MARK_D for d in dens)))
    if not reasons and conf < 0.3:
        reasons.append("Ô có mực sát ngưỡng, chưa chắc có dấu hay không")
    pending = bool(reasons) or conf < 0.3
    if debug is not None:
        debug.update(added=added, densities=[round(d, 3) for d in dens], struck=sorted(struck), votes=sorted(votes), strays=strays, comps=comps)
    return {"label": label, "marked": sorted(votes), "conf": round(conf, 3), "pending": pending,
            "reasons": sorted(set(reasons))}


# Số đo của mẫu phiếu mà mô hình của dự án được huấn luyện (bộ sinh dữ liệu: ô vuông 37 px, cách nhau 43 px, trang 1200x850,
# nền ô xám 242, viền xám 110). Dùng để cảnh báo khi ảnh mẫu của cuộc bầu cử khác nhiều.
REF_BOX, REF_PITCH, REF_ASPECT, REF_FILL, REF_EDGE = 37.0, 43.0, 1200 / 850, 242.0, 110.0


def template_check(tpl, boxes):
    """So ảnh mẫu với mẫu mà mô hình đã học. Trả về {level: ok|warn|bad, issues: [...], measures: {...}}.
    bad = khác nhiều, không nên dùng mô hình; warn = hơi khác, dùng mô hình nhưng cần kiểm tra."""
    H, W = tpl.shape
    w = float(np.mean([b[2] - b[0] for b in boxes]))
    h = float(np.mean([b[3] - b[1] for b in boxes]))
    ys = [(b[1] + b[3]) / 2 for b in boxes]
    pitch = float(np.mean(np.diff(ys))) if len(ys) > 1 else REF_PITCH
    fills, edges = [], []
    for x1, y1, x2, y2 in boxes:
        inner = tpl[y1 + 6:y2 - 6, x1 + 6:x2 - 6]
        if inner.size:
            fills.append(float(inner.mean()))
        ring = np.ones((y2 - y1, x2 - x1), bool)
        ring[2:-2, 2:-2] = False                       # chỉ lấy viền ngoài cùng 2 px
        edges.append(float(tpl[y1:y2, x1:x2][ring].mean()))
    fill, edge = float(np.mean(fills)) if fills else REF_FILL, float(np.mean(edges))
    issues, level = [], "ok"

    def mark(lv):
        nonlocal level
        if lv == "bad" or level == "ok":
            level = lv

    def chk(label, val, ref, soft, hard, fmt):
        d = abs(val - ref) / ref
        if d > soft:
            mark("bad" if d > hard else "warn")
            issues.append(f"{label}: {fmt(val)} (mẫu mô hình đã học: {fmt(ref)})")

    chk("kích thước ô", (w + h) / 2, REF_BOX, 0.12, 0.35, lambda v: f"{v:.0f} px")
    chk("khoảng cách giữa các ô", pitch, REF_PITCH, 0.12, 0.35, lambda v: f"{v:.0f} px")
    chk("tỉ lệ trang rộng/cao", W / H, REF_ASPECT, 0.05, 0.20, lambda v: f"{v:.2f}")
    if abs(w - h) / max(w, h) > 0.15:
        mark("warn")
        issues.append(f"ô không vuông ({w:.0f}x{h:.0f} px)")
    if abs(fill - REF_FILL) > 40:
        mark("warn")
        issues.append(f"nền ô khác (xám {fill:.0f}, mẫu mô hình: {REF_FILL:.0f})")
    if abs(edge - REF_EDGE) > 60:
        mark("warn")
        issues.append(f"viền ô khác (xám {edge:.0f}, mẫu mô hình: {REF_EDGE:.0f})")
    if boxes[0][0] - 70 < 0 or boxes[-1][2] + 15 >= W - 40 or boxes[-1][3] + 60 > H:
        mark("bad")
        issues.append("các vùng đo của mô hình (bên trái ô, dưới danh sách) nằm ngoài trang")
    return {"level": level, "issues": issues,
            "measures": {"box": round((w + h) / 2, 1), "pitch": round(pitch, 1), "aspect": round(W / H, 3), "fill": round(fill), "edge": round(edge)}}


def prepare(template_bytes, n):
    tpl = decode(template_bytes)
    return tpl, detect_boxes(tpl, n)


def process(scan_bytes, tpl, boxes, max_choices, debug=None):
    info = {}
    aligned, ok, why = align(decode(scan_bytes), tpl, boxes, info)
    if debug is not None:
        debug.update(align=info, aligned=aligned, aligned_ok=ok)
    return classify(aligned, tpl, boxes, max_choices, ok, why, debug)
