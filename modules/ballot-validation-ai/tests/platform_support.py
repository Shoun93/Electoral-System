"""Điều kiện nền tảng cho test (WP-O). Trên Linux không test nào bị bỏ qua và không trường hợp nào bị bớt."""
import os
import tempfile
import unittest


def _can_symlink():
    # Windows chỉ cho tạo symlink khi có quyền (lỗi 1314). Lỗi khác thì dừng, không bỏ qua test.
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.symlink(tmp, os.path.join(tmp, "link"), target_is_directory=True)
        except OSError as e:
            if 1314 not in (e.errno, getattr(e, "winerror", None)):
                raise
            return False
    return True


SYMLINKS = _can_symlink()
MKFIFO = hasattr(os, "mkfifo")
needs_symlinks = unittest.skipUnless(SYMLINKS, "không có quyền tạo symlink")


def relative(path, start=os.curdir):
    """{"tương đối": đường dẫn tương đối}; {} khi Windows không có đường dẫn đó (khác ổ đĩa)."""
    try:
        return {"tương đối": os.path.relpath(path, start)}
    except ValueError:
        return {}
