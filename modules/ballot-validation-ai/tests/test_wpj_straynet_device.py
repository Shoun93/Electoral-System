"""WP-J: StrayNet chạy trên cùng DEVICE với các mạng khác. Không phép thử nào huấn luyện: Adam là hàm giả và không
có bước cập nhật trọng số. Ba phép thử CUDA chỉ chạy trên máy có GPU.
"""
import inspect
import io
import os
import sys
import unittest
from unittest import mock

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import numpy as np                                                            # noqa: E402
import torch                                                                  # noqa: E402

import main                                                                  # noqa: E402
import predict                                                               # noqa: E402
import stray_cnn                                                             # noqa: E402
import train_cnn                                                             # noqa: E402
from test_wiring import PipelineCase                                         # noqa: E402

SEED, N, BS = 7, 10, 4
NO_CUDA = "NOT RUN: cần GPU NVIDIA có CUDA; lệnh chạy ở README của module, mục 4"


def pictures(n=N, size=8):
    return (torch.rand(n, size, size, generator=torch.Generator().manual_seed(1)) < 0.3).float().numpy()


class FakeAdam:
    """Không cập nhật gì: chỉ ghi lại tham số đang ở thiết bị nào."""
    devices = set()

    def __init__(self, params, lr):
        FakeAdam.devices = {p.device.type for p in params}

    def zero_grad(self):
        pass

    def step(self):
        pass


def recorded_fit(device):
    """Chạy vòng _fit (2 epoch) với DEVICE giả định; trả về mọi thứ đã đi qua mạng, hàm loss và randperm."""
    seen = {"start": None, "inputs": [], "loss": [], "perms": [], "moved": []}
    real_net, real_loss, real_randperm, real_to = stray_cnn.StrayNet, torch.nn.BCEWithLogitsLoss, torch.randperm, \
        torch.Tensor.to

    class Net(real_net):
        def __init__(self):
            super().__init__()
            seen["start"] = {k: v.clone() for k, v in self.state_dict().items()}

        def forward(self, x):
            seen["inputs"].append((x.device.type, len(x)))
            return super().forward(x)

    class Loss(real_loss):
        def forward(self, out, target):
            seen["loss"].append((self.pos_weight.device.type, out.device.type, target.device.type))
            return super().forward(out, target)

    def randperm(*args, **kwargs):
        seen["perms"].append(real_randperm(*args, **kwargs))
        return seen["perms"][-1]

    def to(tensor, *args, **kwargs):
        if tensor.shape[-2:] == (8, 8) and args[:1] == (device,):
            seen["moved"].append(len(tensor))
        return real_to(tensor, *args, **kwargs)

    y = np.arange(N) % 3 == 0
    with mock.patch.object(stray_cnn, "DEVICE", device, create=True), mock.patch.object(stray_cnn, "StrayNet", Net), \
            mock.patch.object(stray_cnn.torch.optim, "Adam", FakeAdam), \
            mock.patch.object(stray_cnn.nn, "BCEWithLogitsLoss", Loss), \
            mock.patch.object(torch, "randperm", randperm), mock.patch.object(torch.Tensor, "to", to):
        stray_cnn._fit(pictures(), y.astype(int), SEED, epochs=2, bs=BS)
    return seen


class PlacementTests(unittest.TestCase):
    def test_device_is_the_one_of_the_other_networks(self):
        self.assertIs(stray_cnn.DEVICE, train_cnn.DEVICE)
        self.assertNotIn("is_available", inspect.getsource(stray_cnn))        # không dò GPU lần thứ hai

    def test_fit_puts_model_weight_pictures_and_labels_on_the_device(self):
        # "meta" là thiết bị không có dữ liệu: thiếu một lệnh chuyển thì thiết bị ghi lại vẫn là "cpu" hoặc torch báo lỗi.
        seen = recorded_fit("meta")
        self.assertEqual(FakeAdam.devices, {"meta"})
        self.assertEqual(seen["inputs"], [("meta", n) for n in (4, 4, 2)] * 2)
        self.assertEqual(seen["loss"], [("meta",) * 3] * 6)
        self.assertEqual(seen["moved"], [4, 4, 2] * 2)                     # chỉ từng batch, không phải cả tập

    def test_start_weights_and_batch_order_do_not_depend_on_the_device(self):
        torch.manual_seed(SEED)
        start = stray_cnn.StrayNet().state_dict()
        perms = [torch.randperm(N), torch.randperm(N)]
        for device in ("cpu", "meta"):
            with self.subTest(device=device):
                seen = recorded_fit(device)
                self.assertTrue(all(torch.equal(seen["start"][k], v) for k, v in start.items()))
                self.assertEqual([p.tolist() for p in seen["perms"]], [p.tolist() for p in perms])

    def test_predict_follows_the_device_of_its_model(self):
        class Fake(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.weight = torch.nn.Parameter(torch.empty(1, device="meta"))
                self.seen = []

            def forward(self, x):
                self.seen.append((x.device.type, len(x)))
                return torch.zeros(len(x))

        model = Fake()
        real_cpu, returned = torch.Tensor.cpu, []

        def cpu(tensor):
            returned.append(len(tensor))
            return real_cpu(tensor)

        with mock.patch.object(stray_cnn, "DEVICE", "cpu", create=True), \
                mock.patch.object(torch.Tensor, "cpu", cpu):           # mô hình quyết định, không phải DEVICE
            out = stray_cnn.predict(model, pictures(), bs=BS)
        self.assertEqual(returned, [4, 4, 2])                          # kết quả GPU phải về CPU trước .numpy()
        self.assertEqual(model.seen, [("meta", 4), ("meta", 4), ("meta", 2)])
        self.assertEqual((out.dtype, out.tolist()), (np.float32, [0.5] * N))


class CacheDeviceTests(PipelineCase):
    def test_cache_of_another_device_is_not_reused(self):
        computed = []
        with self.pipeline():
            for device in ("cpu", "cpu", "cuda", "cuda", "cpu"):
                before = len(self.calls)
                with mock.patch.object(main, "DEVICE", device):
                    main.main()
                computed.append(self.calls[before:])
        both = ["mark", "stray"]
        self.assertEqual(computed, [both, [], both, [], both])


class CheckpointTests(unittest.TestCase):
    def test_checkpoint_of_a_gpu_run_loads_without_a_gpu(self):
        # Giả lập: ghi nhãn thiết bị "cuda:0" vào file như khi state_dict nằm trên GPU.
        buffer = io.BytesIO()
        with mock.patch.object(torch.serialization, "location_tag", lambda storage: "cuda:0"):
            torch.save([stray_cnn.StrayNet().state_dict()], buffer)
        if not torch.cuda.is_available():                              # nhãn giả có tác dụng thật
            with self.assertRaises(RuntimeError):
                torch.load(io.BytesIO(buffer.getvalue()), weights_only=True)
        with mock.patch.object(predict, "DEVICE", "cuda"):
            models = predict._load_ensemble(predict.StrayNet, buffer.getvalue(), "stray_cnn.pt")
        self.assertEqual({p.device.type for p in models[0].parameters()}, {"cpu"})


@unittest.skipUnless(torch.cuda.is_available(), NO_CUDA)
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
