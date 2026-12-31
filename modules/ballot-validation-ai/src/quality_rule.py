"""Luật chuyển duyệt cho ảnh kém chất lượng: quá nhiều hạt nhỏ (bị đọc thành dấu) hoặc quá mờ. Không học gì, không dùng torch.

Cờ chỉ thêm PENDING_REVIEW, không đổi nhãn hay độ tin cậy, không kết luận gì về phiếu. main.py ghi ngưỡng đã dùng vào
thresholds.json và predict.py đọc lại từ đó, nên số liệu của run và lúc dự đoán dùng cùng ngưỡng.

Hai ngưỡng nằm ở mục `quality` của config.yaml. Chúng được chọn trên phiếu giả lập 1200 x 850, chưa thử trên ảnh quét thật và không phải
ngưỡng nghiệm thu. Số hạt của ảnh bình thường phụ thuộc cỡ ảnh và bộ sinh: đổi một trong hai thì phải đo lại.
"""
import warnings
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from preprocess import binarize_fullres, image_path, read_gray

VERSION = 1           # đổi cách đo (kể cả hai hằng dưới đây) hoặc cách so thì tự tay tăng: predict.py từ chối run bản khác
SPECK = 8             # px: mảng mực nhỏ hơn là hạt
EDGE_PERCENTILE = 99.5
THREADS = 6


def settings(config):
    """Ngưỡng trong config, dưới tên dùng ở thresholds.json. Thiếu hoặc sai thì ValueError."""
    section = config.get("quality")
    values = [section.get(name) for name in ("max_specks", "min_edge")] if isinstance(section, dict) else [None]
    if not all(type(v) in (int, float) and 0 <= v <= 1e9 for v in values):
        raise ValueError("Mục quality của config.yaml thiếu hoặc sai: cần max_specks và min_edge là số từ 0 đến 1e9")
    return {"quality_rule_version": VERSION, "quality_max_specks": values[0], "quality_min_edge": values[1]}


def measure(gray, ink=None):
    """(số hạt, độ sắc nét). ink là ảnh nhị phân của gray nếu đã có.

    Độ sắc nét là gradient Sobel ở phân vị cao chia cho độ tương phản, nên ảnh tối hay nhạt không bị coi là mờ.
    Chỉ có nghĩa khi mực phủ từ khoảng 1% trang, như thẻ in; trang gần như trắng cho giá trị tùy tiện."""
    ink = binarize_fullres(gray) if ink is None else ink
    areas = cv2.connectedComponentsWithStats(ink)[2][1:, cv2.CC_STAT_AREA]
    f = gray.astype(np.float32)
    contrast = max(float(np.median(gray) - np.percentile(gray, 1)), 1.0)
    gradient = np.hypot(cv2.Sobel(f, cv2.CV_32F, 1, 0), cv2.Sobel(f, cv2.CV_32F, 0, 1))
    return int((areas < SPECK).sum()), float(np.percentile(gradient, EDGE_PERCENTILE) / contrast)


def poor_quality(gray, limits, ink=None):
    """(nhiều hạt, mờ) của một ảnh. limits là kết quả của settings hoặc nội dung thresholds.json."""
    specks, edge = measure(gray, ink)
    return specks > limits["quality_max_specks"], edge < limits["quality_min_edge"]


def quality_flags(files, raw_dir, limits, rows=None):
    """poor_quality của từng ảnh, (n, 2) bool, theo thứ tự files. Lỗi nêu dòng của manifest, không nêu tên file;
    rows là các dòng đó (từ 0), mặc định là vị trí trong files."""
    def flag(job):
        row, name = job
        try:
            gray = read_gray(image_path(raw_dir, name))
        except ValueError:                               # tên trỏ ra ngoài thư mục ảnh
            gray = None
        if gray is None:
            raise ValueError(f"Không đọc được ảnh ở dòng {row + 1} của manifest")
        return poor_quality(gray, limits)

    # read_gray dùng catch_warnings, không an toàn luồng: lớp ngoài này trả lại cài đặt cảnh báo sau khi pool xong.
    with warnings.catch_warnings(), ThreadPoolExecutor(THREADS) as pool:
        found = list(pool.map(flag, zip(range(len(files)) if rows is None else rows, files)))
    return np.array(found, dtype=bool).reshape(-1, 2)
