"""Sinh phiếu GIẢ LẬP để thử scan.py (3 hoặc 5 ô, khổ 1200x850). Chỉ dùng cho kiểm thử."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 850
import os
FONT = next((f for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf",
                         "/System/Library/Fonts/Supplemental/Arial.ttf"] if os.path.exists(f)), None)


def template(n, names=None):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    f, f2 = ImageFont.truetype(FONT, 30), ImageFont.truetype(FONT, 26)
    d.text((300, 40), "PHIẾU BẦU CỬ BAN CÁN SỰ LỚP", font=f2, fill=0)
    d.text((100, 120), "Họ và tên: ................................", font=f2, fill=0)
    boxes = []
    for i in range(n):
        yc = 370 + i * 43
        b = (671, yc - 18, 707, yc + 18)
        d.rectangle(b, fill=242, outline=110, width=2)
        d.text((722, yc), (names or ["Nguyễn Văn A", "Trần Văn B", "Lê Thị C", "Lý Thị D", "Phạm Thị E"])[i], font=f, fill=0, anchor="lm")
        boxes.append(b)
    return img, boxes


def _tick(b, jit, w=4):
    cx, cy = (b[0] + b[2]) / 2 + jit[0], (b[1] + b[3]) / 2 + jit[1]
    pts = [(cx + (u - .5) * 36, cy + (v - .5) * 36) for u, v in [(.12, .5), (.42, .82), (.92, .12)]]
    return [(pts, w)]


def _x(b, w=4):
    return [([(b[0] + 6, b[1] + 6), (b[2] - 6, b[3] - 6)], w), ([(b[0] + 6, b[3] - 6), (b[2] - 6, b[1] + 6)], w)]


def _strike(b, w=7):
    e = 4
    return [([(b[0] - e, b[1] - e), (b[2] + e, b[3] + e)], w), ([(b[0] - e, b[3] + e), (b[2] + e, b[1] - e)], w)]


def make(label, n, mx, boxes, rng, base):
    lines, dots = [], []
    j = lambda a=2: (rng.uniform(-a, a), rng.uniform(-a, a))
    mark = lambda i: _x(boxes[i]) if rng.random() < .25 else _tick(boxes[i], j())
    if label == "valid":
        for i in rng.choice(n, int(rng.integers(1, mx + 1)), replace=False):
            lines += mark(i)
    elif label == "multi_mark":
        for i in rng.choice(n, int(rng.integers(mx + 1, n + 1)), replace=False):
            lines += mark(i)
    elif label == "erased":
        for i in range(n):
            if rng.random() < .5:
                lines += _tick(boxes[i], j())
            lines += _strike(boxes[i])
    elif label == "wrong_mark":
        i = int(rng.integers(n))
        if rng.random() < .5:
            lines += _tick((boxes[i][0] - 60, boxes[i][1], boxes[i][0] - 24, boxes[i][3]), j(1))
        else:
            gy = boxes[min(i, n - 2)][3] + 3
            lines += _tick((boxes[i][0], gy - 18, boxes[i][2], gy + 18), j(1))
    elif label == "blank" and rng.random() < .5:
        dots = [(rng.uniform(40, 1150), rng.uniform(790, 830)) for _ in range(3)]
    al = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(al)
    for pts, w in lines:
        d.line(pts, fill=255, width=w, joint="curve")
    for x, y in dots:
        d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=255)
    a = np.asarray(al, np.float32) / 255
    # Nhiễu giống bộ sinh dữ liệu của dự án: vết giấy mờ, xoay +-3 độ, làm mờ 50%, đổi sáng 0.75-1.05, nhiễu hạt sd 2-8
    blob = Image.new("L", (W, H), 0)
    bd = ImageDraw.Draw(blob)
    for _ in range(int(rng.integers(2, 5))):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(60, 160)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=255)
    blob = np.asarray(blob.filter(ImageFilter.GaussianBlur(25)), np.float32) / 255.0
    paper = np.asarray(base, np.float32) * (1.0 - 0.04 * blob)
    arr = np.clip(paper * (1 - a), 0, 255).astype(np.uint8)
    im = Image.fromarray(arr).rotate(float(rng.uniform(-3, 3)), fillcolor=255)
    if rng.random() < .5:
        im = im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.3, 1.2))))
    out = np.asarray(im, np.float32) * float(rng.uniform(.75, 1.05)) + rng.normal(0, float(rng.uniform(2, 8)), (H, W))
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))
