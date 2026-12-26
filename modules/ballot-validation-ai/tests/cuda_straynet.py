"""WP-J: ba phép thử CUDA. Tên file không khớp test*.py nên `discover` không nạp (run_msr.py coi mọi phép thử bị bỏ qua
là thiếu bằng chứng). Chạy riêng: python -m unittest tests.cuda_straynet -v
Đây là cổng trước lượt chạy thật: không có CUDA thì kết thúc bằng FAILED, không bao giờ "OK (skipped)".
"""
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]

import numpy as np                                                            # noqa: E402
import torch                                                                  # noqa: E402

from test_wpj_straynet_device import SEED, pictures, stray_cnn               # noqa: E402

NO_CUDA = "NOT RUN: cần GPU NVIDIA có CUDA; cổng này CHƯA đạt"


def setUpModule():
    if not torch.cuda.is_available():
        raise AssertionError(NO_CUDA)


class CudaTests(unittest.TestCase):
    """Cùng trọng số, ảnh nhiễu dày (ít điểm bằng nhau ở bước lấy max). Không bước tối ưu nào."""

    def nets(self):
        torch.manual_seed(SEED)
        cpu = stray_cnn.StrayNet()
        gpu = stray_cnn.StrayNet().to("cuda")
        gpu.load_state_dict(cpu.state_dict())
        return cpu, gpu

    def gradients(self, model, device):
        x = torch.from_numpy(pictures(8, 64))[:, None].to(device)
        y = (torch.arange(8) % 2).float().to(device)
        loss = torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor(3.0).to(device))(model.train()(x), y)
        loss.backward()
        return [loss.detach().cpu()] + [p.grad.cpu() for p in model.parameters()]

    def test_same_weights_give_the_same_probabilities(self):
        cpu, gpu = self.nets()
        x = pictures(8, 64)
        np.testing.assert_allclose(stray_cnn.predict(gpu.eval(), x), stray_cnn.predict(cpu.eval(), x), rtol=0,
                                   atol=1e-5)

    def test_one_backward_pass_agrees(self):
        # float32 cộng theo thứ tự khác trên cuDNN và oneDNN: sai lệch tương đối cỡ 1e-6 mỗi phép; qua 3 khối
        # conv/BN cho phép 1e-3 tương đối và 1e-5 tuyệt đối (cho gradient gần 0).
        cpu, gpu = self.nets()
        for a, b in zip(self.gradients(gpu, "cuda"), self.gradients(cpu, "cpu")):
            torch.testing.assert_close(a, b, rtol=1e-3, atol=1e-5)

    def test_two_gpu_passes_are_identical_in_deterministic_mode(self):
        old = torch.are_deterministic_algorithms_enabled(), torch.is_deterministic_algorithms_warn_only_enabled()
        self.addCleanup(torch.use_deterministic_algorithms, old[0], warn_only=old[1])
        torch.use_deterministic_algorithms(True)
        first, second = (self.gradients(self.nets()[1], "cuda") for _ in range(2))
        self.assertTrue(all(torch.equal(a, b) for a, b in zip(first, second)))


if __name__ == "__main__":
    unittest.main()
