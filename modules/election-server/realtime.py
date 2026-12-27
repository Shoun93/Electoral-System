"""
Tiện ích thời gian thực (WebSocket Hub), dò địa chỉ mạng LAN và nhận diện thiết bị
cho máy chủ bầu cử KND (modules/election-server/).
"""
import asyncio
import ipaddress
import socket
import threading
from collections import defaultdict
from typing import Any

from fastapi import WebSocket


def detect_lan_ips() -> list[str]:
    """Trả về danh sách địa chỉ IPv4 mạng LAN thực tế của máy chủ (ưu tiên IP định tuyến chính)."""
    found: list[str] = []

    def add_if_lan(ip: str) -> None:
        try:
            addr = ipaddress.ip_address(ip)
        except ValueError:
            return
        if addr.version != 4 or addr.is_loopback or addr.is_link_local or addr.is_unspecified:
            return
        if ip not in found:
            found.append(ip)

    # 1. Dò IP giao diện mạng chính (không gửi gói mạng thực)
    for target in (("8.8.8.8", 80), ("192.168.1.1", 80), ("10.0.0.1", 80)):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(target)
            add_if_lan(s.getsockname()[0])
        except OSError:
            pass
        finally:
            s.close()

    # 2. Bổ sung các IPv4 cục bộ khác của hostname
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            add_if_lan(info[4][0])
    except OSError:
        pass

    # Ưu tiên dải mạng riêng (192.168.x.x, 10.x.x.x, 172.16-31.x.x) lên đầu
    found.sort(key=lambda x: (0 if ipaddress.ip_address(x).is_private else 1, 0 if x.startswith("192.168.") else 1))
    return found


def parse_device_label(user_agent: str) -> str:
    """Rút gọn chuỗi User-Agent thành tên thiết bị dễ đọc cho người dùng."""
    ua = (user_agent or "").strip()
    if not ua:
        return "Trình duyệt chưa rõ"
    low = ua.lower()

    if "iphone" in low:
        os_name = "iPhone"
    elif "ipad" in low:
        os_name = "iPad"
    elif "android" in low:
        os_name = "Android"
    elif "windows" in low:
        os_name = "Windows"
    elif "macintosh" in low or "mac os" in low:
        os_name = "macOS"
    elif "linux" in low:
        os_name = "Linux"
    else:
        os_name = "Thiết bị khác"

    if "edg/" in low or "edga/" in low or "edgios/" in low:
        browser = "Edge"
    elif "opr/" in low or "opera" in low:
        browser = "Opera"
    elif "coc_coc" in low:
        browser = "Cốc Cốc"
    elif "crios/" in low or ("chrome/" in low and "chromium" not in low):
        browser = "Chrome"
    elif "fxios/" in low or "firefox/" in low:
        browser = "Firefox"
    elif "safari/" in low:
        browser = "Safari"
    else:
        browser = "Trình duyệt"

    return f"{browser} · {os_name}"


class RealtimeHub:
    """Quản lý kết nối WebSocket theo kênh và hỗ trợ phát sự kiện an toàn từ cả luồng sync lẫn async."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)
        self._loop: asyncio.AbstractEventLoop | None = None

    async def connect(self, channel: str, ws: WebSocket) -> None:
        await ws.accept()
        loop = asyncio.get_running_loop()
        with self._lock:
            self._loop = loop
            self._channels[channel].add(ws)

    def disconnect(self, channel: str, ws: WebSocket) -> None:
        with self._lock:
            conns = self._channels.get(channel)
            if conns is not None:
                conns.discard(ws)
                if not conns:
                    self._channels.pop(channel, None)

    def is_connected(self, channel: str) -> bool:
        with self._lock:
            return bool(self._channels.get(channel))

    def channel_count(self, channel: str) -> int:
        with self._lock:
            return len(self._channels.get(channel, ()))

    async def broadcast(self, channel: str, payload: dict[str, Any]) -> None:
        with self._lock:
            targets = list(self._channels.get(channel, ()))
        if not targets:
            return
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        if dead:
            with self._lock:
                conns = self._channels.get(channel)
                if conns is not None:
                    for ws in dead:
                        conns.discard(ws)
                    if not conns:
                        self._channels.pop(channel, None)

    def broadcast_sync(self, channel: str, payload: dict[str, Any]) -> None:
        """Gọi an toàn từ route FastAPI đồng bộ (chạy trên threadpool)."""
        with self._lock:
            loop = self._loop
            has_targets = bool(self._channels.get(channel))
        if not has_targets or loop is None or loop.is_closed():
            return
        try:
            running = asyncio.get_running_loop()
            if running is loop:
                loop.create_task(self.broadcast(channel, payload))
                return
        except RuntimeError:
            pass
        try:
            asyncio.run_coroutine_threadsafe(self.broadcast(channel, payload), loop)
        except RuntimeError:
            pass
