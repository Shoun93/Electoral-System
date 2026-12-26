"""WP-J: cổng CUDA trước lượt chạy thật, cho cả ba mạng, trong chế độ tất định của main.py. Không bước tối ưu nào.
Tên file không khớp test*.py nên `discover` không nạp (run_msr.py coi mọi phép thử bị bỏ qua là thiếu bằng chứng).
Chạy riêng: python -m unittest tests.cuda_gate -v
Không có CUDA thì kết thúc bằng FAILED, không bao giờ "OK (skipped)".
"""
import os
import sys
import unittest
from unittest import mock

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]

import numpy as np                                                            # noqa: E402
import torch                                                                  # noqa: E402

from test_wpj_straynet_device import SEED, FakeAdam, main, pictures, stray_cnn, train_cnn   # noqa: E402

NO_CUDA = "NOT RUN: cần GPU NVIDIA có CUDA; cổng này CHƯA đạt"


def setUpModule():
    if not torch.cuda.is_available():
        raise AssertionError(NO_CUDA)
    mode = main._deterministic()          # phép toán không có bản tất định sẽ ném lỗi ở đây, không phải giữa lượt thật
    mode.__enter__()
    unittest.addModuleCleanup(mode.__exit__, None, None, None)


class OtherNetworkTests(unittest.TestCase):
    """Một lượt forward và backward, cỡ ảnh và batch như lượt chạy thật."""

    def backward(self, model, shape, loss, target, **augment):
        x = (torch.rand(shape, generator=torch.Generator().manual_seed(SEED)) < 0.05).float().to("cuda")
        value = loss(model.to("cuda").train()(train_cnn.augment(x, **augment)), target.to("cuda"))
        value.backward()
        self.assertTrue(torch.isfinite(value))
        self.assertTrue(all(torch.isfinite(p.grad).all() for p in model.parameters()))

    def test_ballot_cnn(self):
        n, size, k = main.CFG["cnn"]["batch_size"], main.CFG["preprocess"]["img_size"], len(main.CFG["labels"])
        torch.manual_seed(SEED)
        self.backward(train_cnn.BallotCNN(k, size=size), (n, 1, size, size), torch.nn.CrossEntropyLoss(),
                      torch.arange(n) % k)

    def test_mark_cnn(self):
        n = main.CFG["mark_cnn"]["batch_size"]
        torch.manual_seed(SEED)
        self.backward(train_cnn.MarkCNN(48), (n, 1, 48, 48), torch.nn.BCEWithLogitsLoss(),
                      (torch.arange(n) % 2).float(), max_shift=3)


class StrayFitTests(unittest.TestCase):
    def test_fit_runs_on_the_gpu(self):
        x = (torch.rand(40, 213, 300, generator=torch.Generator().manual_seed(SEED)) < 0.05).float().numpy()
        with mock.patch.object(stray_cnn.torch.optim, "Adam", FakeAdam):       # không cập nhật trọng số
            model = stray_cnn._fit(x, np.arange(40) % 2, SEED, epochs=1)
        gpu = torch.zeros(1).to("cuda").device.type
        self.assertEqual(stray_cnn.DEVICE, "cuda")
        self.assertEqual(FakeAdam.devices, {gpu})
        self.assertEqual({p.device.type for p in model.parameters()}, {gpu})
        self.assertEqual(stray_cnn.predict(model, x).shape, (40,))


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
        first, second = (self.gradients(self.nets()[1], "cuda") for _ in range(2))
        self.assertTrue(all(torch.equal(a, b) for a, b in zip(first, second)))


if __name__ == "__main__":
    unittest.main()
