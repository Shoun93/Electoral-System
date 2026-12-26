r"""
Khởi chạy máy chủ bầu cử KND bằng HTTPS nội bộ (tự sinh chứng chỉ SSL cho IP LAN)
để trình duyệt điện thoại mở được Live Camera quét QR & chụp phiếu trực tiếp trên mạng Wi-Fi.

Cách chạy:
    .venv\Scripts\python.exe run_https.py
Hoặc nhấp đúp file start_https.bat
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import uvicorn

from realtime import detect_lan_ips

HERE = Path(__file__).resolve().parent
SSL_DIR = HERE / "data" / "ssl"
CERT_FILE = SSL_DIR / "cert.pem"
KEY_FILE = SSL_DIR / "key.pem"
SAN_FILE = SSL_DIR / "san.txt"
PORT = int(os.environ.get("KND_HTTPS_PORT", "8443"))


def _find_openssl() -> str | None:
    found = shutil.which("openssl")
    if found:
        return found
    for candidate in (
        r"C:\msys64\ucrt64\bin\openssl.exe",
        r"C:\msys64\usr\bin\openssl.exe",
        r"C:\Program Files\Git\usr\bin\openssl.exe",
        r"C:\Program Files\OpenSSL-Win64\bin\openssl.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def ensure_self_signed_cert(lan_ips: list[str]) -> tuple[Path, Path]:
    SSL_DIR.mkdir(parents=True, exist_ok=True)
    san_items = ["DNS:localhost", "IP:127.0.0.1"] + [f"IP:{ip}" for ip in lan_ips]
    san_str = ",".join(san_items)

    if CERT_FILE.exists() and KEY_FILE.exists() and SAN_FILE.exists():
        if SAN_FILE.read_text(encoding="utf-8").strip() == san_str:
            return CERT_FILE, KEY_FILE

    openssl = _find_openssl()
    if not openssl:
        raise RuntimeError(
            "Không tìm thấy openssl trên máy để tạo chứng chỉ HTTPS cục bộ. "
            "Hãy cài Git for Windows hoặc chạy bằng Cloudflare Tunnel."
        )

    cfg_path = SSL_DIR / "openssl.cnf"
    cfg_path.write_text(
        "[req]\n"
        "default_bits = 2048\n"
        "prompt = no\n"
        "default_md = sha256\n"
        "x509_extensions = v3_req\n"
        "distinguished_name = dn\n\n"
        "[dn]\n"
        "CN = KND Election Server LAN\n\n"
        "[v3_req]\n"
        f"subjectAltName = {san_str}\n",
        encoding="utf-8",
    )

    cmd = [
        openssl, "req", "-x509", "-nodes", "-days", "365",
        "-newkey", "rsa:2048",
        "-keyout", str(KEY_FILE),
        "-out", str(CERT_FILE),
        "-config", str(cfg_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Tạo chứng chỉ HTTPS thất bại: {res.stderr or res.stdout}")
    SAN_FILE.write_text(san_str, encoding="utf-8")
    return CERT_FILE, KEY_FILE


def main() -> None:
    lan_ips = detect_lan_ips()
    cert, key = ensure_self_signed_cert(lan_ips)
    primary = lan_ips[0] if lan_ips else "127.0.0.1"
    print("=" * 68, flush=True)
    print(" KND Election Server — CHẾ ĐỘ HTTPS (Hỗ trợ Live Camera quét QR)", flush=True)
    print(f"  - Trên máy tính : https://localhost:{PORT}", flush=True)
    for ip in lan_ips:
        print(f"  - Trên điện thoại: https://{ip}:{PORT}", flush=True)
    print("  Lưu ý: Lần đầu mở trên điện thoại, bấm 'Nâng cao' -> 'Tiếp tục truy cập'", flush=True)
    print(f"         để chấp nhận chứng chỉ HTTPS mạng LAN ({primary}).", flush=True)
    print("=" * 68, flush=True)
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=PORT,
        ssl_keyfile=str(key),
        ssl_certfile=str(cert),
    )


if __name__ == "__main__":
    main()
