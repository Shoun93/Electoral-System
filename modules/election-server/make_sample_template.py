"""
Tạo ảnh MẪU PHIẾU TRỐNG (thẻ cử tri 5 ô, không có thông tin cử tri) từ bộ sinh dữ liệu của dự án.
Cách dễ nhất: nhấp đúp make_template.bat (cùng thư mục với file này).
Hoặc chạy từ thư mục GỐC repo (nơi có thư mục dataset):
    modules\\election-server\\.venv\\Scripts\\python.exe modules\\election-server\\make_sample_template.py
Ghi mau_phieu_trong.png vào thư mục hiện tại. Dùng để thử với phiếu do dataset/generate_dataset.py sinh ra.
"""
import importlib.util
import os
import sys
import types

try:
    import sklearn.model_selection  # noqa: F401
except ImportError:                  # bộ sinh import sklearn nhưng việc vẽ mẫu không cần
    m, mm = types.ModuleType("sklearn"), types.ModuleType("sklearn.model_selection")
    mm.GroupShuffleSplit = object
    m.model_selection = mm
    sys.modules["sklearn"], sys.modules["sklearn.model_selection"] = m, mm

path = os.path.join(os.getcwd(), "dataset", "generate_dataset.py")
if not os.path.exists(path):
    sys.exit("Không thấy dataset\\generate_dataset.py. Hãy chạy lệnh từ thư mục gốc của repo.")
spec = importlib.util.spec_from_file_location("gen", path)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
voter = {k: "" for k in ["ho_ten", "ngay_sinh", "gioi_tinh", "noi_cu_tru_1", "noi_cu_tru_2", "so_can_cuoc",
                         "so_the_cu_tri", "khu_vuc_bo_phieu", "xa_phuong", "tinh_tp"]}
img, _ = gen.draw_ballot_template(gen.CANDIDATE_NAMES, voter)
img.convert("L").save("mau_phieu_trong.png")
print("Đã ghi mau_phieu_trong.png. Tên ứng viên theo thứ tự:", " | ".join(gen.CANDIDATE_NAMES))
