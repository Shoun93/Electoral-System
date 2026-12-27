"""
Chẩn đoán vì sao một ảnh phiếu bị phân loại như vậy (dùng khi nhiều phiếu bị chuyển sang "chờ xác minh").
Chạy trong thư mục election-server:
    .venv\\Scripts\\python.exe diagnose_scan.py mau_phieu_trong.png 5 3 ballot_02482.png ballot_02490.png
        (tham số: ảnh mẫu, số ô, số chọn tối đa, rồi các ảnh phiếu)
Ghi thêm diag_<tên>_aligned.png (ảnh sau căn chỉnh) và diag_<tên>_added.png (mực thêm vào so với mẫu).
"""
import os
import sys
import traceback

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ballot-validation-ai", "src"))
import bridge  # noqa: E402
import scan  # noqa: E402

if len(sys.argv) < 5:
    sys.exit(__doc__)
tpl, boxes = scan.prepare(open(sys.argv[1], "rb").read(), int(sys.argv[2]))
mx = int(sys.argv[3])
print("Phiên bản OpenCV:", cv2.__version__, "| ô trên mẫu:", boxes)
print("File mô hình của dự án có đủ không:", bridge.available(), "|", bridge.notes() or "(đủ, có tau.json)")
if not (int(sys.argv[2]) == 5 and mx == 3):
    print("LƯU Ý: mô hình của dự án chỉ dùng cho phiếu 5 ô, chọn tối đa 3.")
for path in sys.argv[4:]:
    d = {}
    r = scan.process(open(path, "rb").read(), tpl, boxes, mx, debug=d)
    name = os.path.splitext(os.path.basename(path))[0]
    print("\n==", os.path.basename(path), "==")
    print("kết quả:", r)
    print("căn chỉnh:", d["align"], "| ok:", d["aligned_ok"])
    print("mật độ mực 5 ô:", d["densities"], "| ô bị gạch:", d["struck"], "| ô có dấu:", d["votes"], "| dấu ngoài ô:", d["strays"])
    print("vệt mực (diện tích, tỉ lệ trong ô, x, y), lớn nhất trước:", sorted(d["comps"], reverse=True)[:8])
    if bridge.available():                       # chạy thử CHÍNH MÔ HÌNH của dự án trên ảnh này
        try:
            rm = bridge.process(open(path, "rb").read(), tpl, boxes, mx)
            print(">>> MÔ HÌNH CỦA DỰ ÁN CHẠY ĐƯỢC. Kết quả:", rm)
        except Exception:
            print(">>> MÔ HÌNH CỦA DỰ ÁN KHÔNG CHẠY ĐƯỢC. Chi tiết lỗi:")
            traceback.print_exc()
    else:
        print(">>> Không thấy file mô hình trong ballot-validation-ai\\models, nên không chạy mô hình.")
    cv2.imwrite(f"diag_{name}_aligned.png", d["aligned"])
    cv2.imwrite(f"diag_{name}_added.png", d["added"] * 255)
print("\nĐã ghi các ảnh diag_*.png vào thư mục hiện tại.")
