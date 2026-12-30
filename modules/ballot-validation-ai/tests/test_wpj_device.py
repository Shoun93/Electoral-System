"""WP-J: mạng chạy trên DEVICE của train_cnn (thử qua MarkCNN). Không phép thử nào huấn luyện: Adam là hàm giả và không
có bước cập nhật trọng số. Ba phép thử CUDA nằm ở cuda_gate.py.
"""
import inspect
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [MODULE, os.path.join(MODULE, "src"), os.path.dirname(os.path.abspath(__file__))]

import numpy as np                                                            # noqa: E402
import torch                                                                  # noqa: E402

import cache                                                                 # noqa: E402
import decision                                                              # noqa: E402
import main                                                                  # noqa: E402
import predict                                                               # noqa: E402
import preprocess                                                            # noqa: E402
import stray_rule                                                            # noqa: E402
import train_cnn                                                             # noqa: E402
from test_wiring import PipelineCase                                         # noqa: E402

SEED, N, BS = 7, 10, 4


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
    """Chạy vòng _fit_mark_cnn (2 epoch) với DEVICE giả định; trả về mọi thứ đã đi qua mạng, hàm loss và randperm."""
    seen = {"start": None, "inputs": [], "loss": [], "perms": [], "moved": []}
    real_net, real_loss, real_randperm, real_to = train_cnn.MarkCNN, torch.nn.CrossEntropyLoss, torch.randperm, \
        torch.Tensor.to

    class Net(real_net):
        def __init__(self, size=48):
            super().__init__(size)
            seen["start"] = {k: v.clone() for k, v in self.state_dict().items()}

        def forward(self, x):
            seen["inputs"].append((x.device.type, len(x)))
            return super().forward(x)

    class Loss(real_loss):
        def forward(self, out, target):
            seen["loss"].append((out.device.type, target.device.type))
            return super().forward(out, target)

    def randperm(*args, **kwargs):
        seen["perms"].append(real_randperm(*args, **kwargs))
        return seen["perms"][-1]

    def to(tensor, *args, **kwargs):
        if tensor.shape[-2:] == (8, 8) and args[:1] == (device,):
            seen["moved"].append(len(tensor))
        return real_to(tensor, *args, **kwargs)

    y = np.arange(N) % 3
    with mock.patch.object(train_cnn, "DEVICE", device), mock.patch.object(train_cnn, "MarkCNN", Net), \
            mock.patch.object(train_cnn.torch.optim, "Adam", FakeAdam), \
            mock.patch.object(train_cnn.nn, "CrossEntropyLoss", Loss), \
            mock.patch.object(train_cnn, "augment", lambda x, **k: x), \
            mock.patch.object(torch, "randperm", randperm), mock.patch.object(torch.Tensor, "to", to):
        train_cnn._fit_mark_cnn(pictures(), y, {"epochs": 2, "lr": 1e-3, "batch_size": BS}, SEED)
    return seen


class PlacementTests(unittest.TestCase):
    def test_the_device_is_probed_in_one_place(self):
        for module in (decision, preprocess, stray_rule, cache):
            self.assertNotIn("is_available", inspect.getsource(module), module.__name__)

    def test_tf32_is_off(self):
        # PyTorch bật TF32 cho tích chập theo mặc định; cờ đọc và đặt được cả trên bản CPU.
        self.assertFalse(torch.backends.cudnn.allow_tf32)
        self.assertFalse(torch.backends.cuda.matmul.allow_tf32)

    def test_fit_puts_model_pictures_and_labels_on_the_device(self):
        # "meta" là thiết bị không có dữ liệu: thiếu một lệnh chuyển thì thiết bị ghi lại vẫn là "cpu" hoặc torch báo lỗi.
        seen = recorded_fit("meta")
        self.assertEqual(FakeAdam.devices, {"meta"})
        self.assertEqual(seen["inputs"], [("meta", n) for n in (4, 4, 2)] * 2)
        self.assertEqual(seen["loss"], [("meta",) * 2] * 6)
        self.assertEqual(seen["moved"], [4, 4, 2] * 2)                     # chỉ từng batch, không phải cả tập

    def test_start_weights_and_first_batch_order_do_not_depend_on_the_device(self):
        # Chỉ epoch đầu: dropout của MarkCNN lấy số ngẫu nhiên từ bộ sinh của thiết bị, nên trên CPU nó đổi thứ tự sau.
        torch.manual_seed(SEED)
        start = train_cnn.MarkCNN(8).state_dict()
        first = torch.randperm(N)
        for device in ("cpu", "meta"):
            with self.subTest(device=device):
                seen = recorded_fit(device)
                self.assertTrue(all(torch.equal(seen["start"][k], v) for k, v in start.items()))
                self.assertEqual(seen["perms"][0].tolist(), first.tolist())

    def test_predict_marks_moves_to_the_device_and_returns_to_the_cpu(self):
        class Fake(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.seen = []

            def forward(self, x):
                self.seen.append((x.device.type, len(x)))
                return torch.zeros(len(x), 3)

        model = Fake()
        real_cpu, returned = torch.Tensor.cpu, []

        def cpu(tensor):
            returned.append(len(tensor))
            return real_cpu(tensor)

        crops = np.zeros((2, 5, 8, 8), np.float32)
        real_to, moved = torch.Tensor.to, []

        def to(tensor, *args, **kwargs):
            if args[:1] == ("meta",):                                  # ghi lại, không chuyển: meta không có dữ liệu
                moved.append(len(tensor))
                return tensor
            return real_to(tensor, *args, **kwargs)

        with mock.patch.object(train_cnn, "DEVICE", "meta"), mock.patch.object(torch.Tensor, "to", to), \
                mock.patch.object(torch.Tensor, "cpu", cpu):
            out = train_cnn.predict_marks(model, crops, batch_size=BS)
        self.assertEqual(moved, [4, 4, 2])
        self.assertEqual(returned, [4, 4, 2])                          # kết quả GPU phải về CPU trước .numpy()
        self.assertEqual((out.shape, out.dtype), ((2, 5, 3), np.float64))
        np.testing.assert_array_equal(out, 1 / 3)


class ThreeClassOutputTests(unittest.TestCase):
    def test_probabilities_are_the_double_softmax_of_three_logits(self):
        torch.manual_seed(SEED)
        model = train_cnn.MarkCNN(8).to(train_cnn.DEVICE).eval()
        crops = pictures(10, 8)
        with torch.no_grad():
            logits = model(torch.from_numpy(crops)[:, None].to(train_cnn.DEVICE))
        self.assertEqual(tuple(logits.shape), (10, 3))
        out = train_cnn.predict_marks(model, crops.reshape(2, 5, 8, 8))
        self.assertEqual((out.shape, out.dtype), ((2, 5, 3), np.float64))
        np.testing.assert_allclose(out.sum(2), 1, rtol=0, atol=1e-12)
        np.testing.assert_array_equal(out.reshape(10, 3), torch.softmax(logits.double(), 1).cpu().numpy())


class MarkCacheShapeTests(unittest.TestCase):
    """cache.py chỉ nhận mảng 2-D: (n, 5, 3) nằm trên đĩa dưới dạng (n, 15)."""

    def test_round_trip_and_a_wrong_width_is_not_used(self):
        rng = np.random.default_rng(0)
        probs = {k: rng.dirichlet(np.ones(3), (n, 5)) for k, n in (("tr", 4), ("va", 2), ("te", 3))}
        rows = {k: len(v) for k, v in probs.items()}
        computed = []

        def compute():
            computed.append(1)
            return probs, [train_cnn.MarkCNN()]

        with tempfile.TemporaryDirectory() as d, mock.patch("sys.stdout", io.StringIO()):
            def call():
                return main._cached_ensemble(d, "mark", {"a": np.zeros(1)}, {}, SEED, 2, rows, compute)

            call()
            path = os.path.join(d, "mark_probs.npz")
            with np.load(path) as stored:
                self.assertEqual([stored[k].shape for k in rows], [(4, 15), (2, 15), (3, 15)])
                good_key = str(stored["cache_key"].item())
            out, _ = call()
            self.assertEqual(len(computed), 1)
            for k in rows:
                np.testing.assert_array_equal(out[k], probs[k])
            cache.save_mark_prob_cache(path, good_key, *(probs[k][..., 0] for k in ("tr", "va", "te")))   # rộng 5
            out, _ = call()
            self.assertEqual(len(computed), 2)
            self.assertEqual(out["tr"].shape, (4, 5, 3))


class CacheDeviceTests(PipelineCase):
    def test_cache_of_another_device_is_not_reused(self):
        computed = []
        with self.pipeline():
            for device in ("cpu", "cpu", "cuda", "cuda", "cpu"):
                before = len(self.calls)
                with mock.patch.object(main, "DEVICE", device):
                    main.main()
                computed.append(self.calls[before:])
        both = ["mark"]
        self.assertEqual(computed, [both, [], both, [], both])


class CheckpointTests(unittest.TestCase):
    def test_checkpoint_of_a_gpu_run_loads_without_a_gpu(self):
        # Giả lập: ghi nhãn thiết bị "cuda:0" vào file như khi state_dict nằm trên GPU.
        buffer = io.BytesIO()
        with mock.patch.object(torch.serialization, "location_tag", lambda storage: "cuda:0"):
            torch.save([train_cnn.MarkCNN().state_dict()], buffer)
        if not torch.cuda.is_available():                              # nhãn giả có tác dụng thật
            with self.assertRaises(RuntimeError):
                torch.load(io.BytesIO(buffer.getvalue()), weights_only=True)
        with mock.patch.object(predict, "DEVICE", "cpu"):              # máy nạp không có GPU
            models = predict._load_ensemble(predict.MarkCNN, buffer.getvalue(), "mark_cnn.pt")
        self.assertEqual({p.device.type for p in models[0].parameters()}, {"cpu"})


if __name__ == "__main__":
    unittest.main()
