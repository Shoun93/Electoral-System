"""WP-D1: BallotCNN không được sụp về một lớp. Tensor giả lập dựng ngay trong phép thử; chỉ tối ưu
module BallotCNN, không gọi hàm huấn luyện nào có cổng và không ghi checkpoint.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import torch                                                                  # noqa: E402
from torch.nn import functional as F                                          # noqa: E402

from config import CFG                                                        # noqa: E402
from train_cnn import BallotCNN                                               # noqa: E402

SEEDS = (0, 1, 2)


def setUpModule():
    threads = torch.get_num_threads()              # một luồng: mô hình nhỏ, nhiều luồng chỉ tranh CPU
    unittest.addModuleCleanup(torch.set_num_threads, threads)
    torch.set_num_threads(1)


def tiny_batch(size):
    """5 ảnh cùng một nền nét đen 5%, mỗi ảnh một ô 8x8 ở một vị trí: chỉ vị trí quyết định nhãn."""
    background = torch.rand(1, 1, size, size, generator=torch.Generator().manual_seed(0)) < 0.05
    x = background.float().repeat(5, 1, 1, 1)
    for c in range(5):
        top = size // 8 + c * size // 6
        x[c, 0, top:top + 8, size // 2:size // 2 + 8] = 1
    return x, torch.arange(5)


def optimise(seed, size, steps):
    """Trả về (mô hình, loss của từng bước) với lr trong config."""
    x, y = tiny_batch(size)
    torch.manual_seed(seed)
    model = BallotCNN(5, size=size)
    opt = torch.optim.Adam(model.parameters(), lr=CFG["cnn"]["lr"])
    losses = []
    for _ in range(steps):
        opt.zero_grad()
        loss = F.cross_entropy(model(x), y)
        loss.backward()
        opt.step()
        losses.append(loss.item())
    return model, losses


class BallotCnnTests(unittest.TestCase):
    def test_first_adam_step_does_not_blow_up_at_production_size(self):
        # Bản lỗi: sau bước đầu loss nhảy từ ~1.7 lên 16-22 rồi phần lớn ReLU của lớp 128 chết.
        for seed in SEEDS:
            with self.subTest(seed=seed):
                _, losses = optimise(seed, CFG["preprocess"]["img_size"], steps=2)
                self.assertLess(losses[1], 3.0, losses)

    def test_single_picture_batch_in_train_mode(self):
        x, _ = tiny_batch(64)                          # batch cuối của train_cnn có thể chỉ còn một ảnh
        self.assertEqual(BallotCNN(5, size=64).train()(x[:1]).shape, (1, 5))

    def test_learns_five_classes_in_eval_mode(self):
        x, y = tiny_batch(64)                          # 64x64 cho nhanh; phép thử trên giữ cỡ thật
        for seed in SEEDS:
            with self.subTest(seed=seed):
                model, losses = optimise(seed, 64, steps=30)
                model.eval()
                with torch.no_grad():
                    out = model(x)
                self.assertLess(F.cross_entropy(out, y).item(), 0.7, losses)
                self.assertGreaterEqual((out.argmax(1) == y).float().mean().item(), 0.8)


if __name__ == "__main__":
    unittest.main()
