"""
MÁY CHỦ BẦU CỬ KND (FastAPI + SQLite). Đặt tại modules/election-server/.
Chạy trong thư mục này:  uvicorn main:app --host 0.0.0.0 --port 8000
Phục vụ luôn giao diện (static/index.html) nên không cần cấu hình CORS.

Bầu cử điện tử: bảng `registry` (ai đã bỏ phiếu) tách khỏi bảng `ballots` (lá phiếu ẩn danh,
chỉ có mã biên nhận). Cả hai bảng WITHOUT ROWID để thứ tự ghi không lộ ra qua rowid.
Khi đóng: tính gốc Merkle của các lá phiếu (src/merkle.py) và neo lên hash-chain (src/hashchain.py).
"""
import base64
import collections
import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from realtime import RealtimeHub, detect_lan_ips, parse_device_label

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ballot-validation-ai" / "src"))
try:
    from hashchain import Block          # noqa: E402  (khối của chuỗi khối trong dự án)
except ModuleNotFoundError:              # hashchain mới trên main import cryptography qua secrets_store
    class Block:                         # tương thích định dạng Block của hashchain.py
        def __init__(self, index, data, prev_hash, difficulty, timestamp=None, nonce=0, hash_=None):
            self.index, self.data, self.prev_hash, self.difficulty = index, data, prev_hash, difficulty
            self.timestamp = time.time() if timestamp is None else timestamp
            self.nonce = nonce
            self.hash = hash_ if hash_ is not None else self.mine()

        def compute_hash(self):
            payload = json.dumps({"index": self.index, "timestamp": self.timestamp, "data": self.data,
                                  "prev_hash": self.prev_hash, "nonce": self.nonce},
                                 sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
            return hashlib.sha256(payload).hexdigest()

        def mine(self):
            while True:
                h = self.compute_hash()
                if h.startswith("0" * self.difficulty):
                    return h
                self.nonce += 1

        def to_dict(self):
            return {"index": self.index, "timestamp": self.timestamp, "data": self.data,
                    "prev_hash": self.prev_hash, "nonce": self.nonce, "difficulty": self.difficulty,
                    "hash": self.hash}
from merkle import root as merkle_root   # noqa: E402
try:                                     # phần quét giấy cần opencv-python-headless và numpy
    import scan
    SCAN_ERR = None
except Exception as _e:                  # bầu cử điện tử vẫn chạy nếu thiếu
    scan, SCAN_ERR = None, str(_e)
try:                                     # cầu nối tới mô hình của dự án ballot-validation-ai (cần torch)
    import bridge
except Exception:
    bridge = None
import io
import logging
import threading
import zipfile

APP_VERSION = "v4-mobile-link"
hub = RealtimeHub()
SCAN_PAIRING_TTL = 4 * 3600      # QR ghép nối điện thoại chụp phiếu có hiệu lực 4 giờ
QR_LOGIN_DESKTOP_TTL = 120       # QR đăng nhập máy tính (từ điện thoại) có hiệu lực 120 giây
QR_HANDOFF_MOBILE_TTL = 90       # QR chuyển phiên sang điện thoại có hiệu lực 90 giây
print(f"[KND] main.py {APP_VERSION} | bridge: {'đã import' if bridge is not None else 'KHÔNG import được'}"
      f" | mô hình của dự án: {'tìm thấy' if bridge is not None and bridge.available() else 'không thấy'}"
      f" | opencv/scan: {'ok' if scan is not None else 'thiếu: ' + str(SCAN_ERR)}")

DB_PATH = Path(os.environ.get("KND_DB", HERE / "data" / "election.db"))
CHAIN_DIFFICULTY = 3   # như configs/config.yaml của dự án (hashchain.difficulty)
TZ = timezone(timedelta(hours=7))
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT UNIQUE, email TEXT UNIQUE,
  salt TEXT NOT NULL, pw TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS elections(id TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  type TEXT NOT NULL, descr TEXT, start_ts REAL NOT NULL, end_ts REAL NOT NULL, closed INTEGER NOT NULL DEFAULT 0,
  owner TEXT NOT NULL, cands TEXT NOT NULL, root TEXT);
CREATE TABLE IF NOT EXISTS registry(election_id TEXT, user_id TEXT, PRIMARY KEY(election_id, user_id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS ballots(receipt TEXT PRIMARY KEY, election_id TEXT NOT NULL, choice INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS scan_cfg(election_id TEXT PRIMARY KEY, mx INTEGER NOT NULL, template BLOB NOT NULL, boxes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scan_ballots(id INTEGER PRIMARY KEY AUTOINCREMENT, election_id TEXT NOT NULL, fname TEXT, sha TEXT NOT NULL,
  img BLOB NOT NULL, label TEXT, marked TEXT, conf REAL, reasons TEXT, pending INTEGER NOT NULL,
  final_label TEXT, final_marked TEXT, reviewer TEXT, UNIQUE(election_id, sha));
CREATE TABLE IF NOT EXISTS scan_images(ballot_id INTEGER PRIMARY KEY, img BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS chain_blocks(election_id TEXT, idx INTEGER, kind TEXT, body TEXT NOT NULL, PRIMARY KEY(election_id, idx)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS scan_pairings(token TEXT PRIMARY KEY, election_id TEXT NOT NULL, owner_id TEXT NOT NULL,
  created_ts REAL NOT NULL, expires_ts REAL NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS scan_devices(id TEXT PRIMARY KEY, pairing_token TEXT NOT NULL, election_id TEXT NOT NULL,
  device_token TEXT UNIQUE NOT NULL, label TEXT NOT NULL, uploaded_count INTEGER NOT NULL DEFAULT 0,
  created_ts REAL NOT NULL, last_seen_ts REAL NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS qr_auth_challenges(id TEXT PRIMARY KEY, secret TEXT NOT NULL, direction TEXT NOT NULL,
  status TEXT NOT NULL, user_id TEXT, requester_info TEXT DEFAULT '', issued_token TEXT,
  created_ts REAL NOT NULL, expires_ts REAL NOT NULL, short_code TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_sb_election ON scan_ballots(election_id, final_label);
CREATE INDEX IF NOT EXISTS idx_sd_election ON scan_devices(election_id, revoked);
CREATE INDEX IF NOT EXISTS idx_sp_election ON scan_pairings(election_id, revoked);
"""
_ready = set()


def _open_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, isolation_level=None, timeout=10, check_same_thread=False)
    c.row_factory = sqlite3.Row
    if str(DB_PATH) not in _ready:
        c.executescript(SCHEMA)
        for alter in (
            "ALTER TABLE scan_ballots ADD COLUMN engine TEXT",
            "ALTER TABLE sessions ADD COLUMN device_label TEXT DEFAULT ''",
            "ALTER TABLE sessions ADD COLUMN created_ts REAL DEFAULT 0",
            "ALTER TABLE sessions ADD COLUMN last_seen_ts REAL DEFAULT 0",
            "ALTER TABLE qr_auth_challenges ADD COLUMN short_code TEXT DEFAULT ''",
        ):
            try:
                c.execute(alter)
            except sqlite3.OperationalError:
                pass
        # Ảnh nằm riêng một bảng để sửa nhãn một phiếu không phải ghi lại cả ảnh 1 MB. Chuyển ảnh của bản cũ sang bảng mới (một lần).
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT OR IGNORE INTO scan_images SELECT id, img FROM scan_ballots WHERE length(img) > 0")
        c.execute("UPDATE scan_ballots SET img = x'' WHERE length(img) > 0")
        c.execute("COMMIT")
        _ready.add(str(DB_PATH))
    return c


def conn():
    c = _open_db()
    try:
        yield c
    finally:
        c.close()


def rnd(n):
    return "".join(secrets.choice(ALPHABET) for _ in range(n))


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def user(authorization: str = Header(default=""), c=Depends(conn)):
    tok = authorization.removeprefix("Bearer ").strip()
    row = c.execute(
        "SELECT u.*, s.last_seen_ts AS _last_seen FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?",
        (tok,),
    ).fetchone()
    if not row:
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    now = time.time()
    if now - float(row["_last_seen"] or 0) > 60:
        try:
            c.execute("UPDATE sessions SET last_seen_ts=? WHERE token=?", (now, tok))
        except sqlite3.Error:
            pass
    return row


def session_id_of(tok: str) -> str:
    """ID ẩn danh hóa của phiên (12 ký tự SHA-256) dùng cho màn quản lý thiết bị mà không lộ token thật."""
    return hashlib.sha256(tok.encode()).hexdigest()[:12]


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(max_length=20)
    email: str = Field(max_length=120)
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    id: str
    password: str


class ElectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    type: Literal["e", "s"]
    start: str
    end: str
    desc: str = Field("", max_length=2000)
    cands: list[list[str]] = []


class JoinIn(BaseModel):
    code: str


class VoteIn(BaseModel):
    choice: int


def startup_maintenance():
    """Khi khởi động: dọn nốt phần còn dở, và thu nhỏ file nếu có nhiều chỗ trống do các cuộc bầu cử đã xóa (chỉ một lần)."""
    if not DB_PATH.exists():
        return
    try:
        cleanup_orphans()
        db = sqlite3.connect(DB_PATH, isolation_level=None, timeout=30)
        pages, free, ps = (db.execute(f"PRAGMA {k}").fetchone()[0] for k in ("page_count", "freelist_count", "page_size"))
        if free * ps > 300_000_000 and free > pages / 2:
            print(f"[KND] Đang thu nhỏ cơ sở dữ liệu ({free * ps / 1e6:,.0f} MB trống). Việc này chỉ làm một lần, vui lòng đợi…", flush=True)
            db.execute("VACUUM")
            print("[KND] Đã thu nhỏ cơ sở dữ liệu.", flush=True)
        db.close()
    except sqlite3.Error as ex:
        print("[KND] Bỏ qua bảo trì cơ sở dữ liệu:", ex, flush=True)


app = FastAPI(title="KND Election Server")
_log = logging.getLogger("uvicorn.error")


@app.middleware("http")
async def _no_cache_static(request: Request, call_next):
    res = await call_next(request)
    p = request.url.path
    if p == "/" or p.endswith((".html", ".js", ".css")):
        res.headers["Cache-Control"] = "no-cache"
    return res


@app.exception_handler(Exception)
async def on_error(request, exc):
    """Trả về thông báo lỗi đọc được cho giao diện thay vì "500" trống; traceback vẫn in ở cửa sổ máy chủ."""
    _log.error("Lỗi không xử lý: %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": f"Lỗi máy chủ ({type(exc).__name__}): {exc}"})


def new_session(c, uid, device_label: str = ""):
    tok = secrets.token_urlsafe(32)
    now = time.time()
    c.execute(
        "INSERT INTO sessions(token, user_id, device_label, created_ts, last_seen_ts) VALUES(?,?,?,?,?)",
        (tok, uid, (device_label or "Trình duyệt")[:120], now, now),
    )
    return {"token": tok}


@app.post("/api/register")
def register(b: RegisterIn, request: Request, c=Depends(conn)):
    email, phone = b.email.strip().lower(), b.phone.strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(422, "Email không hợp lệ.")
    if not re.fullmatch(r"\+?\d{8,15}", phone):
        raise HTTPException(422, "Số điện thoại không hợp lệ.")
    salt = secrets.token_hex(16)
    uid = rnd(10)
    try:
        c.execute("INSERT INTO users VALUES(?,?,?,?,?,?)",
                  (uid, b.name.strip(), phone, email, salt, hash_pw(b.password, salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email hoặc số điện thoại này đã có tài khoản. Hãy đăng nhập.")
    return new_session(c, uid, parse_device_label(request.headers.get("user-agent", "")))


@app.post("/api/login")
def login(b: LoginIn, request: Request, c=Depends(conn)):
    k = b.id.strip().lower()
    row = c.execute("SELECT * FROM users WHERE email=? OR phone=?", (k, k)).fetchone()
    if not row or not secrets.compare_digest(row["pw"], hash_pw(b.password, row["salt"])):
        raise HTTPException(401, "Sai tài khoản hoặc mật khẩu.")
    return new_session(c, row["id"], parse_device_label(request.headers.get("user-agent", "")))


@app.get("/api/me")
def me(u=Depends(user)):
    return {"id": u["id"], "name": u["name"], "email": u["email"]}


@app.get("/api/sessions")
def list_sessions(authorization: str = Header(default=""), u=Depends(user), c=Depends(conn)):
    cur_tok = authorization.removeprefix("Bearer ").strip()
    rows = c.execute(
        "SELECT token, device_label, created_ts, last_seen_ts FROM sessions WHERE user_id=? ORDER BY last_seen_ts DESC, created_ts DESC",
        (u["id"],),
    ).fetchall()
    return [
        {
            "id": session_id_of(r["token"]),
            "device_label": r["device_label"] or "Trình duyệt",
            "created_ts": float(r["created_ts"] or 0),
            "last_seen_ts": float(r["last_seen_ts"] or 0),
            "current": secrets.compare_digest(r["token"], cur_tok),
        }
        for r in rows
    ]


@app.delete("/api/sessions/{sid}")
def revoke_session(sid: str, authorization: str = Header(default=""), u=Depends(user), c=Depends(conn)):
    cur_tok = authorization.removeprefix("Bearer ").strip()
    if sid == "others":
        removed = c.execute("DELETE FROM sessions WHERE user_id=? AND token!=?", (u["id"], cur_tok)).rowcount
        return {"revoked": removed}
    rows = c.execute("SELECT token FROM sessions WHERE user_id=?", (u["id"],)).fetchall()
    for r in rows:
        if session_id_of(r["token"]) == sid:
            c.execute("DELETE FROM sessions WHERE token=?", (r["token"],))
            return {"revoked": 1, "was_current": secrets.compare_digest(r["token"], cur_tok)}
    raise HTTPException(404, "Không tìm thấy phiên đăng nhập này.")


@app.get("/api/system/network")
def system_network(request: Request):
    """Cung cấp danh sách địa chỉ truy cập LAN/HTTPS để máy tính tạo mã QR mà điện thoại quét được."""
    public_url = (os.environ.get("KND_PUBLIC_URL") or "").strip().rstrip("/")
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme or "http"
    host_hdr = request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
    port = request.url.port or (443 if proto == "https" else 80)
    if ":" in host_hdr and not host_hdr.endswith("]"):
        try:
            port = int(host_hdr.rsplit(":", 1)[1])
        except ValueError:
            pass
    lan_ips = detect_lan_ips()
    suggested: list[str] = []
    if public_url:
        suggested.append(public_url)
    req_host = host_hdr.split(":")[0].lower() if host_hdr else ""
    if req_host and req_host not in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        origin = f"{proto}://{host_hdr}"
        if origin not in suggested:
            suggested.append(origin)
    for ip in lan_ips:
        default_port = (proto == "http" and port == 80) or (proto == "https" and port == 443)
        url = f"{proto}://{ip}" if default_port else f"{proto}://{ip}:{port}"
        if url not in suggested:
            suggested.append(url)
    return {
        "public_url": public_url,
        "lan_ips": lan_ips,
        "port": port,
        "is_https": proto == "https",
        "suggested_origins": suggested,
    }


def status(e):
    if e["type"] == "s":      # kiểm phiếu giấy diễn ra SAU ngày bỏ phiếu: chỉ đóng khi người tạo đóng, không đóng theo ngày
        return "closed" if e["closed"] else "open"
    now = time.time()
    return "closed" if e["closed"] or now > e["end_ts"] else ("soon" if now < e["start_ts"] else "open")


def _is_empty_election(c, e) -> bool:
    """Cuộc bầu cử quét giấy chưa cấu hình mẫu phiếu trống và chưa có lá phiếu nào."""
    if e["type"] != "s":
        return False
    eid = e["id"]
    has_cfg = c.execute("SELECT 1 FROM scan_cfg WHERE election_id=? LIMIT 1", (eid,)).fetchone() is not None
    if has_cfg:
        return False
    has_ballots = c.execute("SELECT 1 FROM scan_ballots WHERE election_id=? LIMIT 1", (eid,)).fetchone() is not None
    return not has_ballots


def out(c, e, uid):
    s, t = (datetime.fromtimestamp(e[k], TZ) for k in ("start_ts", "end_ts"))
    mine = e["owner"] == uid
    d = {"id": e["id"], "name": e["name"], "type": e["type"], "desc": e["descr"] or "",
         "date": f"{s:%d/%m} – {t:%d/%m/%Y}", "status": status(e), "mine": mine,
         "cands": json.loads(e["cands"]),
         "voted": c.execute("SELECT 1 FROM registry WHERE election_id=? AND user_id=?", (e["id"], uid)).fetchone() is not None}
    if mine:   # mã tham gia và số phiếu chỉ hiện cho người tạo
        d["code"] = e["code"]
        d["count"] = c.execute("SELECT COUNT(*) FROM registry WHERE election_id=?", (e["id"],)).fetchone()[0]
        d["empty"] = _is_empty_election(c, e)
    return d


def get(c, eid):
    e = c.execute("SELECT * FROM elections WHERE id=?", (eid,)).fetchone()
    if not e:
        raise HTTPException(404, "Không tìm thấy cuộc bầu cử.")
    return e


@app.get("/api/elections")
def elections(u=Depends(user), c=Depends(conn)):
    return [out(c, e, u["id"]) for e in c.execute("SELECT * FROM elections ORDER BY start_ts DESC")]


@app.post("/api/elections")
def create(b: ElectionIn, u=Depends(user), c=Depends(conn)):
    try:
        d1, d2 = date.fromisoformat(b.start), date.fromisoformat(b.end)
    except ValueError:
        raise HTTPException(422, "Ngày không hợp lệ.")
    if d2 < d1:
        raise HTTPException(422, "Ngày kết thúc phải sau ngày bắt đầu.")
    cands = [[x[0].strip()[:100], (x[1].strip()[:200] if len(x) > 1 else "")] for x in b.cands if x and x[0].strip()]
    if b.type == "e" and len(cands) < 2:
        raise HTTPException(422, "Cần ít nhất 2 ứng cử viên.")
    start = datetime.combine(d1, dtime(0, 0), TZ).timestamp()
    end = datetime.combine(d2, dtime(23, 59, 59), TZ).timestamp()
    for _ in range(5):
        eid, code = rnd(10), "KND-" + rnd(6)
        try:
            c.execute("INSERT INTO elections VALUES(?,?,?,?,?,?,?,0,?,?,NULL)",
                      (eid, code, b.name.strip(), b.type, b.desc.strip(), start, end, u["id"], json.dumps(cands, ensure_ascii=False)))
            return out(c, get(c, eid), u["id"])
        except sqlite3.IntegrityError:
            continue
    raise HTTPException(500, "Không tạo được mã cuộc bầu cử. Thử lại.")


@app.post("/api/elections/join")
def join(b: JoinIn, u=Depends(user), c=Depends(conn)):
    e = c.execute("SELECT * FROM elections WHERE code=?", (b.code.strip().upper(),)).fetchone()
    if not e:
        raise HTTPException(404, "Không tìm thấy mã này. Kiểm tra lại và thử lần nữa.")
    return out(c, e, u["id"])


@app.post("/api/elections/{eid}/vote")
def vote(eid: str, b: VoteIn, u=Depends(user), c=Depends(conn)):
    receipt = secrets.token_hex(5).upper()
    c.execute("BEGIN IMMEDIATE")
    try:
        e = get(c, eid)
        if e["type"] != "e":
            raise HTTPException(400, "Cuộc bầu cử này không bỏ phiếu trực tiếp trên ứng dụng.")
        s = status(e)
        if s != "open":
            raise HTTPException(409, "Cuộc bầu cử chưa mở." if s == "soon" else "Cuộc bầu cử đã đóng.")
        if not 0 <= b.choice < len(json.loads(e["cands"])):
            raise HTTPException(422, "Lựa chọn không hợp lệ.")
        try:
            c.execute("INSERT INTO registry VALUES(?,?)", (eid, u["id"]))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Bạn đã bỏ phiếu cuộc bầu cử này.")
        c.execute("INSERT INTO ballots VALUES(?,?,?)", (receipt, eid, b.choice))
        count = c.execute("SELECT COUNT(*) FROM registry WHERE election_id=?", (eid,)).fetchone()[0]
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    # Chỉ phát tổng số lượt đã bỏ phiếu — tuyệt đối không gửi lựa chọn hay kết quả tạm tính
    hub.broadcast_sync(f"election:{eid}", {"event": "vote_count", "election_id": eid, "count": count})
    return {"receipt": receipt}


_chain_lock = threading.Lock()


def ballot_pid(sha):
    """Mã giả danh của phiếu trên chuỗi: không dùng tên tệp (theo khuyến nghị trong docs/stride.md)."""
    return sha[:20]


def pred_str(label, marked_json):
    if label is None:
        return "PENDING_REVIEW"
    return label if label != "valid" else "valid:" + ",".join(map(str, json.loads(marked_json or "[]")))


def fast_block(index, data, prev_hash, difficulty):
    """Đào một block cho kết quả GIỐNG HỆT Block của hashchain.py (cùng chuỗi JSON, cùng nonce bắt đầu từ 0),
    nhưng dựng sẵn phần đầu và phần đuôi của chuỗi băm nên nhanh hơn nhiều lần."""
    ts = time.time()
    head = ('{"data": ' + json.dumps(data, sort_keys=True, ensure_ascii=False) + ', "index": ' + json.dumps(index) + ', "nonce": ').encode()
    tail = (', "prev_hash": ' + json.dumps(prev_hash) + ', "timestamp": ' + json.dumps(ts) + '}').encode()
    target, n = "0" * difficulty, 0
    while True:
        h = hashlib.sha256(head + b"%d" % n + tail).hexdigest()
        if h.startswith(target):
            return {"index": index, "timestamp": ts, "data": data, "prev_hash": prev_hash, "nonce": n, "difficulty": difficulty, "hash": h}
        n += 1


def chain_append_many(c, eid, datas):
    """Nối nhiều block trong MỘT giao dịch (một lần ghi đĩa). Chuỗi chỉ thêm, không sửa."""
    if not datas:
        return
    with _chain_lock:
        last = c.execute("SELECT body FROM chain_blocks WHERE election_id=? ORDER BY idx DESC LIMIT 1", (eid,)).fetchone()
        rows = []
        if last is None:
            prev = Block(0, {"genesis": True}, "0", CHAIN_DIFFICULTY).to_dict()
            rows.append((eid, 0, "genesis", json.dumps(prev, ensure_ascii=False)))
        else:
            prev = json.loads(last["body"])
        for data in datas:
            prev = fast_block(prev["index"] + 1, data, prev["hash"], CHAIN_DIFFICULTY)
            rows.append((eid, prev["index"], str(data.get("type", "")), json.dumps(prev, ensure_ascii=False)))
        c.execute("BEGIN IMMEDIATE")
        try:
            c.executemany("INSERT INTO chain_blocks VALUES(?,?,?,?)", rows)
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise


def chain_append(c, eid, data):
    chain_append_many(c, eid, [data])


def verify_blocks(blocks):
    """Băm lại toàn chuỗi (cùng cách hashchain.py). Trả về (hợp_lệ, chỉ_số_block_lỗi)."""
    for i, b in enumerate(blocks):
        h = Block(b["index"], b["data"], b["prev_hash"], b["difficulty"], timestamp=b["timestamp"], nonce=b["nonce"], hash_=b["hash"]).compute_hash()
        if (h != b["hash"] or b["index"] != i or not b["hash"].startswith("0" * b["difficulty"])
                or b["prev_hash"] != ("0" if i == 0 else blocks[i - 1]["hash"])):
            return False, i
    return True, None


def chain_blocks(c, eid):
    return [json.loads(r["body"]) for r in c.execute("SELECT body FROM chain_blocks WHERE election_id=? ORDER BY idx", (eid,))]


def ensure_anchor(c, eid, engine, mx, n):
    """Neo mã băm mô hình (hoặc bộ luật), ảnh mẫu và cấu hình trước khi ghi phiếu, như block model_anchor trong main.py của dự án."""
    models = bridge.model_hashes() if engine == "models" and bridge is not None else {"scan_py_sha256": hashlib.sha256((HERE / "scan.py").read_bytes()).hexdigest()}
    sig = {"type": "model_anchor", "engine": engine, "template_sha256": _tpl_sha.get(eid), "template_check": (_compat.get(eid) or {}).get("level"), "max": mx, "candidates": n, "models": models}
    last = c.execute("SELECT body FROM chain_blocks WHERE election_id=? AND kind='model_anchor' ORDER BY idx DESC LIMIT 1", (eid,)).fetchone()
    if last is None or json.loads(last["body"])["data"] != sig:
        chain_append(c, eid, sig)


EMPTY_MERKLE_ROOT = hashlib.sha256(b"").hexdigest()


def scan_leaf_hash(ballot_id, pred, conf, image_sha256):
    """Tạo lá SHA-256 hex 64 ký tự cho phiếu quét giấy, tương thích merkle.py v2 (PD-14)."""
    return hashlib.sha256(f"{ballot_id}|{pred}|{conf:.4f}|{image_sha256}".encode()).hexdigest()


def compute_merkle_root(ls):
    """Tính gốc Merkle qua merkle.py v2; lô 0 phiếu dùng mã băm rỗng thay vì ném ValueError."""
    return merkle_root(ls) if ls else EMPTY_MERKLE_ROOT


def leaves(c, eid):
    if c.execute("SELECT type FROM elections WHERE id=?", (eid,)).fetchone()[0] == "s":
        rows = c.execute("SELECT sha, conf, final_label, final_marked, reviewer FROM scan_ballots WHERE election_id=? ORDER BY sha", (eid,)).fetchall()
        return [scan_leaf_hash(ballot_pid(r["sha"]), pred_str(r["final_label"], r["final_marked"]),
                               1.0 if r["reviewer"] else float(r["conf"] or 0), r["sha"]) for r in rows]
    rows = c.execute("SELECT receipt, choice FROM ballots WHERE election_id=? ORDER BY receipt", (eid,)).fetchall()
    return [hashlib.sha256(f"{eid}|{r['receipt']}|{r['choice']}".encode()).hexdigest() for r in rows]


def finalize(c, e):
    """Chốt gốc Merkle một lần và neo lên hash-chain."""
    if e["root"]:
        return e["root"]
    ls = leaves(c, e["id"])
    r = compute_merkle_root(ls)
    c.execute("BEGIN IMMEDIATE")
    done = c.execute("UPDATE elections SET root=?, closed=1 WHERE id=? AND root IS NULL", (r, e["id"])).rowcount
    c.execute("COMMIT")
    if done:
        chain_append(c, e["id"], {"type": "election_close", "election_id": e["id"], "root": r, "count": len(ls)})
    return c.execute("SELECT root FROM elections WHERE id=?", (e["id"],)).fetchone()[0]


_cleanup_lock = threading.Lock()


def cleanup_orphans():
    """Dọn ảnh và phiếu của các cuộc bầu cử đã xóa, từng nhóm nhỏ để không khóa cơ sở dữ liệu lâu. Chạy ở luồng nền."""
    if not _cleanup_lock.acquire(blocking=False):
        return
    try:
        db = sqlite3.connect(DB_PATH, isolation_level=None, timeout=30, check_same_thread=False)
        db.row_factory = sqlite3.Row
        while True:
            ids = [r[0] for r in db.execute("SELECT id FROM scan_ballots WHERE election_id NOT IN (SELECT id FROM elections) LIMIT 20")]
            if not ids:
                break
            q = ",".join("?" * len(ids))
            db.execute("BEGIN IMMEDIATE")
            db.execute(f"DELETE FROM scan_images WHERE ballot_id IN ({q})", ids)
            db.execute(f"DELETE FROM scan_ballots WHERE id IN ({q})", ids)
            db.execute("COMMIT")
            time.sleep(0.02)
        for t in ("scan_cfg", "scan_pairings", "scan_devices", "chain_blocks", "ballots", "registry"):
            db.execute(f"DELETE FROM {t} WHERE election_id NOT IN (SELECT id FROM elections)")
        db.close()
    except Exception as ex:
        logging.getLogger("uvicorn.error").error("Dọn dữ liệu cuộc bầu cử đã xóa bị lỗi: %s", ex)
    finally:
        _cleanup_lock.release()


@app.delete("/api/elections/{eid}")
def delete_election(eid: str, u=Depends(user), c=Depends(conn)):
    """Xóa vĩnh viễn một cuộc bầu cử ĐÃ KẾT THÚC của chính người tạo (phiếu, ảnh, cấu hình, chuỗi blockchain).
    Cuộc bầu cử biến mất ngay; phần ảnh nặng được dọn dần ở luồng nền để yêu cầu không phải chờ."""
    e = get(c, eid)
    if e["owner"] != u["id"]:
        raise HTTPException(403, "Chỉ người tạo mới xóa được cuộc bầu cử.")
    if status(e) != "closed" and not _is_empty_election(c, e):
        raise HTTPException(409, "Chỉ xóa được cuộc bầu cử đã kết thúc hoặc chưa cấu hình dữ liệu. Hãy đóng cuộc bầu cử trước.")
    freed = c.execute("SELECT COALESCE(SUM(LENGTH(i.img)), 0) FROM scan_images i JOIN scan_ballots b ON b.id = i.ballot_id "
                      "WHERE b.election_id=?", (eid,)).fetchone()[0]
    c.execute("BEGIN IMMEDIATE")
    try:
        for t in ("scan_cfg", "scan_pairings", "scan_devices", "chain_blocks", "ballots", "registry"):
            c.execute(f"DELETE FROM {t} WHERE election_id=?", (eid,))
        c.execute("DELETE FROM elections WHERE id=?", (eid,))
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    for k in [k for k in _cache if k[0] == eid]:
        _cache.pop(k, None)
    _tpl_sha.pop(eid, None)
    threading.Thread(target=cleanup_orphans, daemon=True).start()
    return {"deleted": True, "freed_mb": round(freed / 1e6, 1)}


@app.post("/api/elections/{eid}/close")
def close(eid: str, invalidate_pending: int = 0, u=Depends(user), c=Depends(conn)):
    e = get(c, eid)
    if e["owner"] != u["id"]:
        raise HTTPException(403, "Chỉ người tạo mới đóng được cuộc bầu cử.")
    if e["type"] == "s":
        pend = c.execute("SELECT id, sha FROM scan_ballots WHERE election_id=? AND final_label IS NULL", (eid,)).fetchall()
        if pend and not invalidate_pending:
            raise HTTPException(409, f"Còn {len(pend)} phiếu chờ xác minh. Hãy xác minh hết, hoặc chọn xác định các phiếu này là không hợp lệ rồi đóng.")
        if pend:                                  # người tạo chọn: mọi phiếu chưa xác minh tính là KHÔNG HỢP LỆ
            c.execute("UPDATE scan_ballots SET final_label='unverified', final_marked='[]', reviewer=? WHERE election_id=? AND final_label IS NULL",
                      (u["name"], eid))
            chain_append_many(c, eid, [{"type": "ballot_reviewed", "ballot_id": ballot_pid(r["sha"]), "pred": "unverified",
                                        "previous": "PENDING_REVIEW", "reviewer": u["id"], "bulk": True} for r in pend]
                              + [{"type": "bulk_invalidate", "count": len(pend), "reviewer": u["id"]}])
    c.execute("UPDATE elections SET closed=1 WHERE id=?", (eid,))
    root = finalize(c, get(c, eid))
    hub.broadcast_sync(f"election:{eid}", {"event": "election_closed", "election_id": eid, "root": root})
    if e["type"] == "s":
        c.execute("UPDATE scan_pairings SET revoked=1 WHERE election_id=?", (eid,))
        dev_rows = c.execute("SELECT id FROM scan_devices WHERE election_id=? AND revoked=0", (eid,)).fetchall()
        c.execute("UPDATE scan_devices SET revoked=1 WHERE election_id=?", (eid,))
        for dr in dev_rows:
            hub.broadcast_sync(f"scan_device:{dr['id']}", {"event": "election_closed", "election_id": eid})
    return {"root": root}


@app.get("/api/elections/{eid}/results")
def results(eid: str, u=Depends(user), c=Depends(conn)):
    e = get(c, eid)
    if status(e) != "closed":
        raise HTTPException(403, "Kết quả chỉ hiện sau khi cuộc bầu cử đóng.")
    root = finalize(c, e)
    names = [x[0] for x in json.loads(e["cands"])]
    if e["type"] == "s":
        cnt, inv, total = [0] * len(names), collections.Counter(), 0
        for r in c.execute("SELECT final_label, final_marked FROM scan_ballots WHERE election_id=?", (eid,)):
            total += 1
            if r["final_label"] == "valid":
                for i in json.loads(r["final_marked"]):
                    cnt[i] += 1
            else:
                inv[r["final_label"]] += 1
        cfg_row = c.execute("SELECT mx FROM scan_cfg WHERE election_id=?", (eid,)).fetchone()
        mx = cfg_row["mx"] if cfg_row else 1
        return {"name": e["name"], "counts": [{"name": n, "votes": v} for n, v in zip(names, cnt)], "total": total,
                "valid": total - sum(inv.values()), "invalid": dict(inv), "scan": True, "root": root,
                "invalid_list": invalid_list(c, eid, mx)}
    cnt = [0] * len(names)
    for r in c.execute("SELECT choice FROM ballots WHERE election_id=?", (eid,)):
        cnt[r[0]] += 1
    return {"name": e["name"], "counts": [{"name": n, "votes": v} for n, v in zip(names, cnt)],
            "total": sum(cnt), "root": root}


@app.get("/api/elections/{eid}/verify/{receipt}")
def verify(eid: str, receipt: str, u=Depends(user), c=Depends(conn)):
    e = get(c, eid)
    if status(e) != "closed":
        raise HTTPException(403, "Chỉ kiểm tra được sau khi cuộc bầu cử đóng.")
    root = finalize(c, e)
    row = c.execute("SELECT choice FROM ballots WHERE election_id=? AND receipt=?", (eid, receipt.strip().upper())).fetchone()
    if not row:
        return {"found": False}
    ls = leaves(c, eid)
    leaf = hashlib.sha256(f"{eid}|{receipt.strip().upper()}|{row['choice']}".encode()).hexdigest()
    ok = leaf in ls and compute_merkle_root(ls) == root
    return {"found": ok, "choice": json.loads(e["cands"])[row["choice"]][0] if ok else None}


class ScanCfgIn(BaseModel):
    names: list[str]
    max: int = Field(ge=1)
    template: str


class ScanImgIn(BaseModel):
    name: str = Field("", max_length=200)
    data: str


class ReviewIn(BaseModel):
    label: str
    marked: list[int] = []


def scan_owner(c, eid, u):
    e = get(c, eid)
    if e["owner"] != u["id"]:
        raise HTTPException(403, "Chỉ người tạo mới quản lý được phiếu quét.")
    if e["type"] != "s":
        raise HTTPException(400, "Đây không phải cuộc bầu cử quét giấy.")
    if scan is None:
        raise HTTPException(501, f"Máy chủ chưa cài opencv-python-headless và numpy ({SCAN_ERR}).")
    return e


def from_data_url(s):
    try:
        return base64.b64decode(s.split(",", 1)[-1], validate=False)
    except Exception:
        raise HTTPException(422, "Dữ liệu ảnh không hợp lệ.")


_cache = {}
_tpl_sha = {}
_compat = {}
_engine_err = {}


def cfg_of(c, eid):
    r = c.execute("SELECT * FROM scan_cfg WHERE election_id=?", (eid,)).fetchone()
    if not r:
        raise HTTPException(409, "Chưa cấu hình phiếu. Hãy tải ảnh mẫu phiếu trống trước.")
    key = (eid, hashlib.sha256(r["template"]).hexdigest())
    if key not in _cache:
        _cache[key] = scan.decode(r["template"])
        _tpl_sha[eid] = key[1]
        _compat[eid] = scan.template_check(_cache[key], [tuple(b) for b in json.loads(r["boxes"])])
    return _cache[key], [tuple(b) for b in json.loads(r["boxes"])], r["mx"]


@app.post("/api/elections/{eid}/scan/config")
def scan_config(eid: str, b: ScanCfgIn, u=Depends(user), c=Depends(conn)):
    e = scan_owner(c, eid, u)
    names = [n.strip()[:100] for n in b.names if n.strip()]
    if len(names) < 2:
        raise HTTPException(422, "Cần ít nhất 2 ứng viên.")
    if b.max > len(names):
        raise HTTPException(422, "Số lựa chọn tối đa không được vượt số ứng viên.")
    if c.execute("SELECT 1 FROM scan_ballots WHERE election_id=? LIMIT 1", (eid,)).fetchone():
        raise HTTPException(409, "Đã có phiếu được tải lên, không đổi cấu hình được nữa.")
    tpl = from_data_url(b.template)
    try:
        _, boxes = scan.prepare(tpl, len(names))
    except ValueError as ex:
        raise HTTPException(422, str(ex))
    c.execute("INSERT OR REPLACE INTO scan_cfg VALUES(?,?,?,?)", (eid, b.max, tpl, json.dumps(boxes)))
    c.execute("UPDATE elections SET cands=? WHERE id=?", (json.dumps([[n, ""] for n in names], ensure_ascii=False), eid))
    return {"boxes": len(boxes)}


LABEL_VI = {"valid": "Hợp lệ", "unverified": "Chưa xác minh", "blank": "Phiếu trắng", "erased": "Gạch xóa", "wrong_mark": "Sai vị trí", "multi_mark": "Chọn quá nhiều"}


def explain(label, marked, mx):
    if label == "unverified":
        return "Chưa được xác minh trước khi đóng cuộc bầu cử, nên tính là không hợp lệ."
    if label == "blank":
        return "Phiếu trắng: không có dấu nào trong các ô."
    if label == "erased":
        return "Gạch xóa toàn bộ danh sách ứng viên."
    if label == "wrong_mark":
        return "Dấu đặt ngoài ô hoặc ghi thêm ngoài danh sách ứng viên."
    if label == "multi_mark":
        return (f"Chọn {len(marked)} ứng viên, vượt mức tối đa {mx}." if len(marked) > mx
                else f"Chọn quá nhiều ứng viên (tối đa {mx}).")
    return ""


def pick_engine(n, mx, compat=None):
    """Dùng mô hình của dự án khi đúng cấu hình đã huấn luyện (5 ô, chọn tối đa 3) VÀ ảnh mẫu không khác nhiều mẫu mô hình đã học."""
    if compat is not None and compat.get("level") == "bad":
        return "rules"
    return "models" if bridge is not None and n == 5 and mx == 3 and bridge.available() else "rules"


def ingest(c, eid, tpl, boxes, mx, name, data):
    sha = hashlib.sha256(data).hexdigest()
    if c.execute("SELECT 1 FROM scan_ballots WHERE election_id=? AND sha=?", (eid, sha)).fetchone():
        return {"duplicate": True}
    engine = pick_engine(len(boxes), mx, _compat.get(eid))
    try:
        if engine == "models":
            try:
                r = bridge.process(data, tpl, boxes, mx)
                _engine_err.clear()
            except ValueError:
                raise
            except Exception as ex:              # lỗi nạp hoặc chạy mô hình: dùng luật dự phòng, không dừng cả lô
                _engine_err["msg"] = f"{type(ex).__name__}: {ex}"
                logging.getLogger("uvicorn.error").error("Mô hình của dự án lỗi, dùng luật dự phòng: %s", _engine_err["msg"], exc_info=ex)
                engine = "rules"
                r = scan.process(data, tpl, boxes, mx)
        else:
            r = scan.process(data, tpl, boxes, mx)
    except ValueError as ex:
        raise HTTPException(422, str(ex))
    fin = (None, None) if r["pending"] else (r["label"], json.dumps(r["marked"]))
    c.execute("BEGIN IMMEDIATE")
    try:
        cur = c.execute("INSERT INTO scan_ballots(election_id,fname,sha,img,label,marked,conf,reasons,pending,final_label,final_marked,engine) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (eid, name, sha, b"", r["label"], json.dumps(r["marked"]), r["conf"],
                         json.dumps(r["reasons"], ensure_ascii=False), int(r["pending"]), fin[0], fin[1], engine))
        c.execute("INSERT INTO scan_images VALUES(?,?)", (cur.lastrowid, data))
        c.execute("COMMIT")
    except sqlite3.IntegrityError:               # hai yêu cầu cùng gửi một ảnh
        c.execute("ROLLBACK")
        return {"duplicate": True}
    except BaseException:
        c.execute("ROLLBACK")
        raise
    ensure_anchor(c, eid, engine, mx, len(boxes))
    chain_append(c, eid, {"type": "ballot_classified", "ballot_id": ballot_pid(sha), "pred": pred_str(fin[0], fin[1]),
                          "conf": round(float(r["conf"]), 4), "image_sha256": sha, "engine": engine, "suggested": r["label"]})
    return {"duplicate": False, "label": r["label"], "label_vi": LABEL_VI.get(r["label"], r["label"]),
            "pending": r["pending"], "conf": round(float(r["conf"]), 4), "reasons": r["reasons"]}


@app.post("/api/elections/{eid}/scan/images")
def scan_image(eid: str, b: ScanImgIn, u=Depends(user), c=Depends(conn)):
    e = scan_owner(c, eid, u)
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã được đóng nên không tải thêm phiếu được.")
    tpl, boxes, mx = cfg_of(c, eid)
    r = ingest(c, eid, tpl, boxes, mx, b.name, from_data_url(b.data))
    if not r.get("duplicate"):
        hub.broadcast_sync(f"election:{eid}", {"event": "scan_ballot_ingested", "election_id": eid,
                                               "label": r.get("label"), "pending": bool(r.get("pending"))})
    return r


def archive_ingest(c, eid, tpl, boxes, mx, raw):
    if not raw:
        raise HTTPException(422, "Máy chủ nhận được tệp rỗng (0 byte). Tệp có thể bị hỏng, hoặc đang ở OneDrive mà chưa tải về máy. "
                                 "Hãy chép tệp ra một thư mục thường (ví dụ Desktop), kiểm tra mở được rồi chọn lại.")
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:
        raise HTTPException(422, f"Tệp ZIP không hợp lệ (máy chủ nhận {len(raw):,} byte). Hãy thử giải nén tệp bằng Windows để kiểm tra; "
                                 "nếu hỏng, nén lại bằng chuột phải > Send to > Compressed (zipped) folder.")
    items = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX")
             and i.filename.lower().endswith((".jpg", ".jpeg", ".png"))]
    total = sum(i.file_size for i in items)
    if len(items) > 5000 or total > 2_000_000_000 or any(i.file_size > 25_000_000 for i in items):
        raise HTTPException(422, f"Tệp ZIP quá lớn: {len(items)} ảnh, {total / 1e6:,.0f} MB sau giải nén "
                                 "(tối đa 5000 ảnh, mỗi ảnh 25 MB, tổng 2000 MB). Hãy chia thành nhiều ZIP nhỏ hơn.")
    if not items:
        raise HTTPException(422, "Không có ảnh JPG hoặc PNG trong tệp ZIP.")
    ok = dup = 0
    errors = []
    for i in sorted(items, key=lambda x: x.filename):
        try:
            r = ingest(c, eid, tpl, boxes, mx, i.filename.rsplit("/", 1)[-1], z.read(i))
            dup += r["duplicate"]
            ok += not r["duplicate"]
        except HTTPException as ex:
            errors.append({"name": i.filename, "message": ex.detail})
        except Exception as ex:                 # ảnh hỏng, ZIP có mật khẩu hoặc nén kiểu không hỗ trợ: bỏ qua ảnh đó, không dừng cả lô
            errors.append({"name": i.filename, "message": f"{type(ex).__name__}: {ex}"})
    return {"ok": ok, "dup": dup, "errors": errors}


@app.post("/api/elections/{eid}/scan/archive")
def scan_archive(eid: str, b: ScanImgIn, u=Depends(user), c=Depends(conn)):
    """Nhận một tệp ZIP chứa nhiều ảnh JPG/PNG (dạng data URL trong JSON) và xử lý từng ảnh."""
    e = scan_owner(c, eid, u)
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã được đóng nên không tải thêm phiếu được.")
    tpl, boxes, mx = cfg_of(c, eid)
    return archive_ingest(c, eid, tpl, boxes, mx, from_data_url(b.data))


def handle_upload(eid, name, data, u, c):
    e = scan_owner(c, eid, u)
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã được đóng nên không tải thêm phiếu được.")
    tpl, boxes, mx = cfg_of(c, eid)
    if data[:4] == b"PK\x03\x04" or name.lower().endswith(".zip"):
        return archive_ingest(c, eid, tpl, boxes, mx, data)
    if not data:
        raise HTTPException(422, f"Tệp {name} rỗng (0 byte).")
    r = ingest(c, eid, tpl, boxes, mx, name, data)
    return {"ok": int(not r["duplicate"]), "dup": int(r["duplicate"]), "errors": []}


@app.post("/api/elections/{eid}/scan/upload")
async def scan_upload(eid: str, request: Request, name: str = "", u=Depends(user), c=Depends(conn)):
    """Nhận tệp nhị phân (một ảnh hoặc một ZIP) trực tiếp trong thân yêu cầu, không qua base64."""
    data = await request.body()
    res = await run_in_threadpool(handle_upload, eid, name[:200], data, u, c)
    if res.get("ok"):
        hub.broadcast_sync(f"election:{eid}", {"event": "scan_ballot_ingested", "election_id": eid, "ok": res["ok"]})
    return res


def invalid_list(c, eid, mx):
    out = []
    for r in c.execute("SELECT id, fname, final_label, final_marked, reviewer, label, marked, reasons, engine FROM scan_ballots "
                       "WHERE election_id=? AND final_label IS NOT NULL AND final_label!='valid' ORDER BY id LIMIT 1000", (eid,)):
        fm = json.loads(r["final_marked"] or "[]")
        am = json.loads(r["marked"] or "[]")
        out.append({
            "id": r["id"],
            "fname": r["fname"],
            "label": r["final_label"],
            "why": explain(r["final_label"], fm, mx)
                   + (f" (hệ thống đã gợi ý: {LABEL_VI.get(r['label'], r['label'])})" if r["final_label"] == "unverified" else ""),
            "by": r["reviewer"],
            "marked": fm if fm else am,
            "ai_label": r["label"],
            "reasons": json.loads(r["reasons"] or "[]"),
            "engine": r["engine"] or "rules",
        })
    return out


@app.get("/api/elections/{eid}/scan")
def scan_state(eid: str, u=Depends(user), c=Depends(conn)):
    e = scan_owner(c, eid, u)
    cfg = c.execute("SELECT mx FROM scan_cfg WHERE election_id=?", (eid,)).fetchone()
    names = [x[0] for x in json.loads(e["cands"])]
    tally, inv, total, auto = [0] * len(names), collections.Counter(), 0, 0
    pend = []
    nm = pm = 0
    for r in c.execute("SELECT id, fname, label, marked, conf, reasons, final_label, final_marked, reviewer, engine, pending "
                       "FROM scan_ballots WHERE election_id=? ORDER BY id", (eid,)):
        total += 1
        if r["engine"] == "models":
            nm += 1
            pm += 1 if r["pending"] else 0
        if r["final_label"] is None:
            pend.append({"id": r["id"], "fname": r["fname"], "label": r["label"], "marked": json.loads(r["marked"]),
                         "conf": r["conf"], "reasons": json.loads(r["reasons"]), "engine": r["engine"] or "rules"})
            continue
        auto += 0 if r["reviewer"] else 1
        if r["final_label"] == "valid":
            for i in json.loads(r["final_marked"]):
                tally[i] += 1
        else:
            inv[r["final_label"]] += 1
    mx = cfg["mx"] if cfg else 1
    compat = None
    if cfg:
        try:
            cfg_of(c, eid)
            compat = _compat.get(eid)
        except HTTPException:
            pass
    warn = (f"Tỉ lệ phiếu chờ xác minh cao ({pm / nm:.0%} trên {nm} phiếu chạy bằng mô hình). Mô hình có thể không hợp với loại phiếu này: "
            "hãy kiểm tra kết quả, hoặc dùng bộ luật dự phòng.") if nm >= 20 and pm / nm > 0.4 else None
    return {"configured": cfg is not None, "names": names, "max": mx, "total": total,
            "auto": auto, "tally": tally, "invalid": dict(inv), "pending": pend,
            "invalid_list": invalid_list(c, eid, mx), "engine": "rules" if (not cfg or _engine_err.get("msg")) else pick_engine(len(names), mx, compat),
            "engine_possible": bool(cfg) and pick_engine(len(names), mx, compat) == "models", "engine_error": _engine_err.get("msg"),
            "engine_note": getattr(bridge, "notes", lambda: "")() if (bridge is not None and cfg and pick_engine(len(names), mx, compat) == "models") else "",
            "compat": compat, "engine_warning": warn}


@app.get("/api/scan/ballots/{bid}/image")
def scan_ballot_image(bid: int, u=Depends(user), c=Depends(conn)):
    r = c.execute("SELECT election_id FROM scan_ballots WHERE id=?", (bid,)).fetchone()
    if not r:
        raise HTTPException(404, "Không tìm thấy phiếu.")
    scan_owner(c, r["election_id"], u)
    img = c.execute("SELECT img FROM scan_images WHERE ballot_id=?", (bid,)).fetchone()["img"]
    return Response(img, media_type="image/png" if img[:4] == b"\x89PNG" else "image/jpeg")


@app.post("/api/scan/ballots/{bid}/review")
def scan_review(bid: int, b: ReviewIn, u=Depends(user), c=Depends(conn)):
    r = c.execute("SELECT election_id, final_label, sha FROM scan_ballots WHERE id=?", (bid,)).fetchone()
    if not r:
        raise HTTPException(404, "Không tìm thấy phiếu.")
    e = scan_owner(c, r["election_id"], u)
    if e["closed"]:
        raise HTTPException(409, "Cuộc bầu cử đã đóng.")
    if b.label not in scan.LABELS:
        raise HTTPException(422, "Nhãn không hợp lệ.")
    n = len(json.loads(e["cands"]))
    mx = c.execute("SELECT mx FROM scan_cfg WHERE election_id=?", (e["id"],)).fetchone()["mx"]
    marked = sorted(set(b.marked)) if b.label == "valid" else []
    if any(not 0 <= i < n for i in marked):
        raise HTTPException(422, "Ứng viên không hợp lệ.")
    if b.label == "valid" and not 1 <= len(marked) <= mx:
        raise HTTPException(422, f"Phiếu hợp lệ phải chọn từ 1 đến {mx} ứng viên.")
    c.execute("UPDATE scan_ballots SET final_label=?, final_marked=?, reviewer=? WHERE id=?",
              (b.label, json.dumps(marked), u["name"], bid))
    chain_append(c, r["election_id"], {"type": "ballot_reviewed", "ballot_id": ballot_pid(r["sha"]), "pred": pred_str(b.label, json.dumps(marked)),
                                       "previous": pred_str(r["final_label"], None) if r["final_label"] is None else r["final_label"], "reviewer": u["id"]})
    hub.broadcast_sync(f"election:{r['election_id']}", {"event": "scan_ballot_reviewed", "election_id": r["election_id"], "ballot_id": bid})
    return {"ok": True}


def chain_state(c, e, deep, detail):
    eid = e["id"]
    blocks = chain_blocks(c, eid)
    valid, bad = verify_blocks(blocks)
    mism, root_ok = [], None
    if e["type"] == "s":
        expected = {}
        for b in blocks:
            d = b["data"]
            if d.get("type") in ("ballot_classified", "ballot_reviewed"):
                prev = expected.get(d["ballot_id"], {})
                expected[d["ballot_id"]] = {"pred": d["pred"], "sha": d.get("image_sha256", prev.get("sha"))}
        seen = set()
        rows = c.execute("SELECT id, fname, sha, final_label, final_marked FROM scan_ballots WHERE election_id=?", (eid,)).fetchall()
        for r in rows:
            pid = ballot_pid(r["sha"])
            seen.add(pid)
            ex = expected.get(pid)
            if ex is None or ex["pred"] != pred_str(r["final_label"], r["final_marked"]) or ex["sha"] != r["sha"]:
                mism.append({"fname": r["fname"] if detail else "(ẩn)", "why": "Nhãn hoặc mã ảnh trong cơ sở dữ liệu khác với chuỗi"})
            elif deep:
                img = c.execute("SELECT img FROM scan_images WHERE ballot_id=?", (r["id"],)).fetchone()
                if img is None or hashlib.sha256(img["img"]).hexdigest() != r["sha"]:
                    mism.append({"fname": r["fname"] if detail else "(ẩn)", "why": "Ảnh đã bị thay: mã băm không khớp"})
        for pid in expected:
            if pid not in seen:
                mism.append({"fname": "(không còn trong cơ sở dữ liệu)", "why": "Chuỗi có phiếu mà cơ sở dữ liệu không còn"})
    if e["root"]:
        close = [b for b in blocks if b["data"].get("type") == "election_close"]
        root_ok = bool(close) and close[-1]["data"]["root"] == e["root"] == compute_merkle_root(leaves(c, eid))
    return {"blocks": len(blocks), "valid": valid, "bad_index": bad, "head": blocks[-1]["hash"] if blocks else None,
            "anchors": sum(1 for b in blocks if b["data"].get("type") == "model_anchor"),
            "consistent": not mism, "mismatches": mism[:30], "mismatch_count": len(mism), "root_ok": root_ok, "deep": deep}


@app.get("/api/elections/{eid}/chain")
def chain_info(eid: str, deep: int = 0, u=Depends(user), c=Depends(conn)):
    e = get(c, eid)
    return chain_state(c, e, bool(deep), e["owner"] == u["id"])


@app.get("/api/elections/{eid}/chain/export")
def chain_export(eid: str, u=Depends(user), c=Depends(conn)):
    """Toàn bộ chuỗi (định dạng của hashchain.py: HashChain.load đọc được). Không chứa tên tệp hay tên người."""
    get(c, eid)
    return chain_blocks(c, eid)


@app.get("/api/elections/{eid}/chain/batch")
def chain_batch(eid: str, u=Depends(user), c=Depends(conn)):
    """Lô Merkle (cùng định dạng results/fabric_batch.json) để chaincode CommitBatch/VerifyBatch của Fabric dùng."""
    e = get(c, eid)
    if status(e) != "closed":
        raise HTTPException(403, "Chỉ xuất lô Merkle sau khi cuộc bầu cử đóng.")
    ls = leaves(c, eid)
    return {"batch_id": eid, "root": finalize(c, e), "count": len(ls), "leaves": ls}


@app.post("/api/elections/{eid}/chain/selftest")
def chain_selftest(eid: str, u=Depends(user), c=Depends(conn)):
    """Mô phỏng kẻ gian sửa một block trong BẢN SAO của chuỗi, rồi kiểm tra chuỗi có phát hiện không (không đụng dữ liệu thật)."""
    get(c, eid)
    blocks = chain_blocks(c, eid)
    if len(blocks) < 3:
        raise HTTPException(409, "Chuỗi còn quá ngắn để mô phỏng. Hãy tải ít nhất vài phiếu.")
    k = len(blocks) // 2
    blocks[k]["data"] = dict(blocks[k]["data"], pred="valid:0" if blocks[k]["data"].get("pred") != "valid:0" else "blank")
    ok, bad = verify_blocks(blocks)
    return {"detected": not ok, "bad_index": bad, "tampered_index": k, "total": len(blocks)}


# ==========================================================================
# LIÊN KẾT ĐIỆN THOẠI <-> MÁY TÍNH: GHÉP NỐI CHỤP PHIẾU, ĐĂNG NHẬP QR & WEBSOCKET
# ==========================================================================


def _scan_devices_payload(c, eid: str) -> list[dict]:
    rows = c.execute(
        "SELECT id, label, uploaded_count, created_ts, last_seen_ts FROM scan_devices "
        "WHERE election_id=? AND revoked=0 ORDER BY created_ts DESC",
        (eid,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "label": r["label"],
            "uploaded_count": r["uploaded_count"],
            "created_ts": r["created_ts"],
            "last_seen_ts": r["last_seen_ts"],
            "online": hub.is_connected(f"scan_device:{r['id']}"),
        }
        for r in rows
    ]


def _broadcast_scan_devices(c, eid: str) -> None:
    hub.broadcast_sync(
        f"election:{eid}",
        {"event": "scan_device_update", "election_id": eid, "devices": _scan_devices_payload(c, eid)},
    )


def _template_ratio(c, eid: str) -> float:
    try:
        tpl, _, _ = cfg_of(c, eid)
        h, w = tpl.shape[:2]
        if h > 0 and w > 0:
            return round(w / h, 4)
    except Exception:
        pass
    return round(1200 / 850, 4)


def scan_device_auth(x_scan_device_token: str = Header(default=""), c=Depends(conn)):
    tok = x_scan_device_token.strip()
    if not tok:
        raise HTTPException(401, "Thiếu mã phiên thiết bị chụp phiếu.")
    dev = c.execute("SELECT * FROM scan_devices WHERE device_token=?", (tok,)).fetchone()
    if not dev or dev["revoked"]:
        raise HTTPException(401, "Thiết bị này đã bị ngắt kết nối hoặc mã ghép nối đã bị thu hồi.")
    pair = c.execute("SELECT revoked, expires_ts FROM scan_pairings WHERE token=?", (dev["pairing_token"],)).fetchone()
    if not pair or pair["revoked"] or pair["expires_ts"] < time.time():
        raise HTTPException(401, "Mã ghép nối chụp phiếu đã hết hạn hoặc bị thu hồi.")
    e = get(c, dev["election_id"])
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã đóng, không thể tiếp tục gửi ảnh phiếu.")
    return dev, e


class RemoteJoinIn(BaseModel):
    pairing_token: str
    label: str = Field("", max_length=80)


@app.post("/api/elections/{eid}/scan/pairing")
def create_scan_pairing(eid: str, force_new: int = 0, disconnect_devices: int = 0, u=Depends(user), c=Depends(conn)):
    e = scan_owner(c, eid, u)
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã đóng.")
    cfg_of(c, eid)  # bắt buộc đã cấu hình mẫu phiếu trống trước khi ghép nối điện thoại
    now = time.time()
    existing = c.execute(
        "SELECT * FROM scan_pairings WHERE election_id=? AND revoked=0 AND expires_ts>? ORDER BY created_ts DESC LIMIT 1",
        (eid, now),
    ).fetchone()
    if existing and not force_new:
        return {
            "pairing_token": existing["token"],
            "election_id": eid,
            "election_name": e["name"],
            "expires_ts": existing["expires_ts"],
            "devices": _scan_devices_payload(c, eid),
        }
    c.execute("UPDATE scan_pairings SET revoked=1 WHERE election_id=? AND revoked=0", (eid,))
    if disconnect_devices:
        old_devs = c.execute("SELECT id FROM scan_devices WHERE election_id=? AND revoked=0", (eid,)).fetchall()
        c.execute("UPDATE scan_devices SET revoked=1 WHERE election_id=? AND revoked=0", (eid,))
        for dr in old_devs:
            hub.broadcast_sync(f"scan_device:{dr['id']}", {"event": "revoked", "reason": "Mã ghép nối đã được tạo mới."})
    tok = secrets.token_urlsafe(24)
    exp = now + SCAN_PAIRING_TTL
    c.execute("INSERT INTO scan_pairings VALUES(?,?,?,?,?,0)", (tok, eid, u["id"], now, exp))
    _broadcast_scan_devices(c, eid)
    return {
        "pairing_token": tok,
        "election_id": eid,
        "election_name": e["name"],
        "expires_ts": exp,
        "devices": _scan_devices_payload(c, eid),
    }


@app.delete("/api/elections/{eid}/scan/pairing")
def revoke_scan_pairing(eid: str, keep_devices: int = 0, u=Depends(user), c=Depends(conn)):
    scan_owner(c, eid, u)
    c.execute("UPDATE scan_pairings SET revoked=1 WHERE election_id=? AND revoked=0", (eid,))
    disconnected = 0
    if not keep_devices:
        old_devs = c.execute("SELECT id FROM scan_devices WHERE election_id=? AND revoked=0", (eid,)).fetchall()
        c.execute("UPDATE scan_devices SET revoked=1 WHERE election_id=? AND revoked=0", (eid,))
        disconnected = len(old_devs)
        for dr in old_devs:
            hub.broadcast_sync(f"scan_device:{dr['id']}", {"event": "revoked", "reason": "Người tổ chức đã thu hồi mã ghép nối."})
    _broadcast_scan_devices(c, eid)
    return {"revoked": True, "disconnected": disconnected}


@app.get("/api/elections/{eid}/scan/devices")
def list_scan_devices(eid: str, u=Depends(user), c=Depends(conn)):
    scan_owner(c, eid, u)
    now = time.time()
    pair = c.execute(
        "SELECT token, expires_ts FROM scan_pairings WHERE election_id=? AND revoked=0 AND expires_ts>? ORDER BY created_ts DESC LIMIT 1",
        (eid, now),
    ).fetchone()
    return {
        "pairing_token": pair["token"] if pair else None,
        "expires_ts": pair["expires_ts"] if pair else None,
        "devices": _scan_devices_payload(c, eid),
    }


@app.delete("/api/elections/{eid}/scan/devices/{did}")
def disconnect_scan_device(eid: str, did: str, u=Depends(user), c=Depends(conn)):
    scan_owner(c, eid, u)
    row = c.execute("SELECT id FROM scan_devices WHERE id=? AND election_id=?", (did, eid)).fetchone()
    if not row:
        raise HTTPException(404, "Không tìm thấy thiết bị chụp phiếu.")
    c.execute("UPDATE scan_devices SET revoked=1 WHERE id=?", (did,))
    hub.broadcast_sync(f"scan_device:{did}", {"event": "revoked", "reason": "Máy tính đã ngắt kết nối thiết bị này."})
    _broadcast_scan_devices(c, eid)
    return {"disconnected": True}


@app.post("/api/scan/remote/join")
def remote_scan_join(b: RemoteJoinIn, request: Request, c=Depends(conn)):
    now = time.time()
    pair = c.execute("SELECT * FROM scan_pairings WHERE token=?", (b.pairing_token.strip(),)).fetchone()
    if not pair or pair["revoked"] or pair["expires_ts"] < now:
        raise HTTPException(401, "Mã QR ghép nối không hợp lệ, đã hết hạn hoặc đã bị thu hồi.")
    e = get(c, pair["election_id"])
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã đóng.")
    cfg = c.execute("SELECT mx FROM scan_cfg WHERE election_id=?", (e["id"],)).fetchone()
    if not cfg:
        raise HTTPException(409, "Cuộc bầu cử chưa cấu hình mẫu phiếu trống.")
    did = "SD-" + rnd(8)
    dtok = secrets.token_urlsafe(32)
    label = (b.label.strip() or parse_device_label(request.headers.get("user-agent", "")))[:80]
    c.execute(
        "INSERT INTO scan_devices VALUES(?,?,?,?,?,0,?,?,0)",
        (did, pair["token"], e["id"], dtok, label, now, now),
    )
    _broadcast_scan_devices(c, e["id"])
    return {
        "device_id": did,
        "device_token": dtok,
        "label": label,
        "election_id": e["id"],
        "election_name": e["name"],
        "max": cfg["mx"],
        "candidates": [x[0] for x in json.loads(e["cands"])],
        "template_ratio": _template_ratio(c, e["id"]),
        "expires_ts": pair["expires_ts"],
    }


@app.get("/api/scan/remote/info")
def remote_scan_info(auth=Depends(scan_device_auth), c=Depends(conn)):
    dev, e = auth
    cfg = c.execute("SELECT mx FROM scan_cfg WHERE election_id=?", (e["id"],)).fetchone()
    total_election = c.execute("SELECT COUNT(*) FROM scan_ballots WHERE election_id=?", (e["id"],)).fetchone()[0]
    return {
        "device_id": dev["id"],
        "label": dev["label"],
        "uploaded_count": dev["uploaded_count"],
        "election_id": e["id"],
        "election_name": e["name"],
        "election_total": total_election,
        "max": cfg["mx"] if cfg else 1,
        "candidates": [x[0] for x in json.loads(e["cands"])],
        "template_ratio": _template_ratio(c, e["id"]),
        "status": status(e),
    }


def _handle_remote_upload(dev, e, name: str, data: bytes, c):
    if scan is None:
        raise HTTPException(501, f"Máy chủ chưa cài opencv-python-headless và numpy ({SCAN_ERR}).")
    if not data:
        raise HTTPException(422, "Ảnh trống (0 byte).")
    if len(data) > 25_000_000:
        raise HTTPException(422, "Ảnh quá lớn (tối đa 25 MB).")
    tpl, boxes, mx = cfg_of(c, e["id"])
    r = ingest(c, e["id"], tpl, boxes, mx, name or f"phone_{int(time.time())}.jpg", data)
    now = time.time()
    if not r["duplicate"]:
        c.execute("UPDATE scan_devices SET uploaded_count=uploaded_count+1, last_seen_ts=? WHERE id=?", (now, dev["id"]))
    else:
        c.execute("UPDATE scan_devices SET last_seen_ts=? WHERE id=?", (now, dev["id"]))
    up_cnt = c.execute("SELECT uploaded_count FROM scan_devices WHERE id=?", (dev["id"],)).fetchone()[0]
    total_election = c.execute("SELECT COUNT(*) FROM scan_ballots WHERE election_id=?", (e["id"],)).fetchone()[0]
    pend_cnt = c.execute("SELECT COUNT(*) FROM scan_ballots WHERE election_id=? AND final_label IS NULL", (e["id"],)).fetchone()[0]
    if not r["duplicate"]:
        hub.broadcast_sync(
            f"election:{e['id']}",
            {
                "event": "scan_ballot_ingested",
                "election_id": e["id"],
                "total": total_election,
                "pending_count": pend_cnt,
                "label": r.get("label"),
                "label_vi": r.get("label_vi"),
                "pending": bool(r.get("pending")),
                "device_id": dev["id"],
                "device_label": dev["label"],
            },
        )
        _broadcast_scan_devices(c, e["id"])
    return {**r, "uploaded_count": up_cnt, "election_total": total_election}


@app.post("/api/scan/remote/upload")
async def remote_scan_upload(request: Request, name: str = "", auth=Depends(scan_device_auth), c=Depends(conn)):
    """Điện thoại đã ghép nối gửi ảnh phiếu bầu trực tiếp lên máy chủ, chỉ có quyền scan_upload."""
    dev, e = auth
    data = await request.body()
    return await run_in_threadpool(_handle_remote_upload, dev, e, name[:200], data, c)


# ---------- Đăng nhập & Chuyển phiên 2 chiều qua QR ----------


class QrCreateIn(BaseModel):
    direction: Literal["to_desktop", "to_mobile"] = "to_desktop"


class QrPollIn(BaseModel):
    secret: str


class QrClaimCodeIn(BaseModel):
    code: str


def _decode_qr_bytes(raw: bytes) -> str:
    """Giải mã mã QR từ ảnh chụp màn hình máy tính bằng OpenCV (đa tỉ lệ để chống sọc moiré LCD)."""
    if scan is None:
        raise HTTPException(501, f"Máy chủ chưa cài OpenCV để giải mã ảnh QR ({SCAN_ERR}).")
    if not raw or len(raw) > 15_000_000:
        raise HTTPException(422, "Ảnh không hợp lệ hoặc quá lớn (tối đa 15 MB).")
    import cv2
    import numpy as np

    arr = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(422, "Không đọc được tệp ảnh (hãy chụp ảnh JPG hoặc PNG).")

    det = cv2.QRCodeDetector()

    def try_detect(frame) -> str:
        val, _, _ = det.detectAndDecode(frame)
        if val and val.strip():
            return val.strip()
        try:
            ok, vals, _, _ = det.detectAndDecodeMulti(frame)
            if ok and vals:
                for v in vals:
                    if v and v.strip():
                        return v.strip()
        except Exception:
            pass
        return ""

    h, w = img.shape[:2]
    candidates = []
    # 1. Thử các kích thước giảm dần để triệt moiré khi chụp màn hình laptop
    for max_side in (1400, 900, 600):
        if max(h, w) > max_side:
            scale = max_side / max(h, w)
            resized = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        else:
            resized = img
        candidates.append(resized)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        candidates.append(gray)
        # Tăng tương phản + lọc mờ nhẹ khử sọc màn hình
        blur = cv2.GaussianBlur(gray, (3, 3), 0)
        _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        candidates.append(otsu)

    for frame in candidates:
        found = try_detect(frame)
        if found:
            return found

    raise HTTPException(422, "Không nhận diện được mã QR trong ảnh. Hãy đưa camera lại gần mã QR, tránh bị chói rồi chụp lại.")


@app.post("/api/qr/decode")
async def qr_decode_image(request: Request):
    """Giải mã mã QR trực tiếp từ ảnh chụp trên trình duyệt điện thoại (hoạt động cả khi chạy HTTP LAN)."""
    raw = await request.body()
    text = await run_in_threadpool(_decode_qr_bytes, raw)
    return {"text": text}


@app.post("/api/auth/qr/create")
def qr_auth_create(b: QrCreateIn, request: Request, authorization: str = Header(default=""), c=Depends(conn)):
    now = time.time()
    # Dọn các challenge hết hạn cũ
    c.execute("DELETE FROM qr_auth_challenges WHERE expires_ts < ?", (now - 300,))
    cid = "QR-" + rnd(10)
    sec = secrets.token_urlsafe(24)
    ua = parse_device_label(request.headers.get("user-agent", ""))
    client_ip = request.client.host if request.client else ""
    req_info = f"{ua} ({client_ip})" if client_ip else ua

    if b.direction == "to_mobile":
        tok = authorization.removeprefix("Bearer ").strip()
        row = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (tok,)).fetchone()
        if not row:
            raise HTTPException(401, "Vui lòng đăng nhập trước khi tạo mã chuyển phiên sang điện thoại.")
        exp = now + QR_HANDOFF_MOBILE_TTL
        short_code = rnd(6)
        c.execute(
            "INSERT INTO qr_auth_challenges(id,secret,direction,status,user_id,requester_info,issued_token,created_ts,expires_ts,short_code) "
            "VALUES(?,?,?,?,?,?,NULL,?,?,?)",
            (cid, sec, "to_mobile", "pending", row["id"], req_info, now, exp, short_code),
        )
        return {"id": cid, "secret": sec, "short_code": short_code, "direction": "to_mobile", "expires_ts": exp, "ttl": QR_HANDOFF_MOBILE_TTL}

    exp = now + QR_LOGIN_DESKTOP_TTL
    c.execute(
        "INSERT INTO qr_auth_challenges(id,secret,direction,status,user_id,requester_info,issued_token,created_ts,expires_ts,short_code) "
        "VALUES(?,?,?,?,NULL,?,NULL,?,?,'')",
        (cid, sec, "to_desktop", "pending", req_info, now, exp),
    )
    return {"id": cid, "secret": sec, "direction": "to_desktop", "expires_ts": exp, "ttl": QR_LOGIN_DESKTOP_TTL}


@app.get("/api/auth/qr/{cid}")
def qr_auth_info(cid: str, c=Depends(conn)):
    row = c.execute("SELECT * FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Mã QR đăng nhập không tồn tại hoặc đã bị hủy.")
    now = time.time()
    expired = row["expires_ts"] < now
    st = "expired" if (expired and row["status"] == "pending") else row["status"]
    user_name = None
    if row["direction"] == "to_mobile" and row["user_id"]:
        ur = c.execute("SELECT name, email FROM users WHERE id=?", (row["user_id"],)).fetchone()
        if ur:
            user_name = ur["name"]
    return {
        "id": row["id"],
        "direction": row["direction"],
        "status": st,
        "requester_info": row["requester_info"],
        "user_name": user_name,
        "expires_ts": row["expires_ts"],
    }


@app.post("/api/auth/qr/{cid}/approve")
def qr_auth_approve(cid: str, u=Depends(user), c=Depends(conn)):
    """Chiều A: Điện thoại đã đăng nhập bấm xác nhận cho máy tính đang hiện QR đăng nhập."""
    now = time.time()
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT * FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
        if not row or row["direction"] != "to_desktop":
            raise HTTPException(404, "Không tìm thấy yêu cầu đăng nhập QR hợp lệ.")
        if row["status"] != "pending":
            raise HTTPException(409, "Mã QR này đã được sử dụng hoặc đã bị hủy.")
        if row["expires_ts"] < now:
            raise HTTPException(410, "Mã QR đã hết hạn. Hãy làm mới mã trên máy tính.")
        sess = new_session(c, u["id"], row["requester_info"] or "Máy tính (QR)")
        c.execute(
            "UPDATE qr_auth_challenges SET status='approved', user_id=?, issued_token=? WHERE id=? AND status='pending'",
            (u["id"], sess["token"], cid),
        )
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    hub.broadcast_sync(f"qr_auth:{cid}", {"event": "approved", "token": sess["token"], "user_name": u["name"]})
    return {"ok": True, "requester_info": row["requester_info"]}


@app.post("/api/auth/qr/{cid}/poll")
def qr_auth_poll(cid: str, b: QrPollIn, c=Depends(conn)):
    """Fallback polling cho máy tính (khi WebSocket bị gián đoạn); mỗi token chỉ được lấy ra đúng 1 lần."""
    now = time.time()
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT * FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
        if not row or not secrets.compare_digest(row["secret"], b.secret):
            raise HTTPException(404, "Không tìm thấy phiên QR.")
        if row["status"] == "approved" and row["issued_token"]:
            tok = row["issued_token"]
            c.execute("UPDATE qr_auth_challenges SET status='consumed', issued_token=NULL WHERE id=?", (cid,))
            c.execute("COMMIT")
            return {"status": "approved", "token": tok}
        st = "expired" if (row["status"] == "pending" and row["expires_ts"] < now) else row["status"]
        c.execute("COMMIT")
        return {"status": st}
    except BaseException:
        c.execute("ROLLBACK")
        raise


@app.post("/api/auth/qr/{cid}/claim")
def qr_auth_claim(cid: str, b: QrPollIn, request: Request, c=Depends(conn)):
    """Chiều B: Điện thoại quét QR chuyển phiên từ máy tính và nhận session token riêng (dùng 1 lần)."""
    now = time.time()
    dev_label = parse_device_label(request.headers.get("user-agent", ""))
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT * FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
        if not row or row["direction"] != "to_mobile" or not secrets.compare_digest(row["secret"], b.secret):
            raise HTTPException(404, "Mã QR chuyển phiên không hợp lệ.")
        if row["status"] != "pending":
            raise HTTPException(409, "Mã QR này đã được dùng hoặc đã bị hủy.")
        if row["expires_ts"] < now:
            raise HTTPException(410, "Mã QR đã hết hạn. Hãy tạo mã mới trên máy tính.")
        ur = c.execute("SELECT id, name, email FROM users WHERE id=?", (row["user_id"],)).fetchone()
        if not ur:
            raise HTTPException(404, "Tài khoản không còn tồn tại.")
        sess = new_session(c, ur["id"], dev_label)
        c.execute("UPDATE qr_auth_challenges SET status='consumed' WHERE id=? AND status='pending'", (cid,))
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    hub.broadcast_sync(f"qr_auth:{cid}", {"event": "claimed", "device_label": dev_label})
    return {"token": sess["token"], "user": {"id": ur["id"], "name": ur["name"], "email": ur["email"]}}


@app.post("/api/auth/qr/claim-code")
def qr_auth_claim_by_code(b: QrClaimCodeIn, request: Request, c=Depends(conn)):
    """Chiều B (dự phòng 6 ký tự): Điện thoại nhập mã nhanh 6 ký tự hiển thị dưới QR trên máy tính để đăng nhập 1 lần."""
    code = re.sub(r"[^A-Z0-9]", "", b.code.strip().upper())
    if len(code) != 6:
        raise HTTPException(422, "Mã nhanh phải gồm đúng 6 ký tự.")
    now = time.time()
    dev_label = parse_device_label(request.headers.get("user-agent", ""))
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute(
            "SELECT * FROM qr_auth_challenges WHERE short_code=? AND direction='to_mobile' ORDER BY created_ts DESC LIMIT 1",
            (code,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Không tìm thấy mã chuyển phiên này. Hãy kiểm tra lại mã trên máy tính.")
        if row["status"] != "pending":
            raise HTTPException(409, "Mã này đã được sử dụng hoặc đã bị hủy.")
        if row["expires_ts"] < now:
            raise HTTPException(410, "Mã đã hết hạn (90 giây). Hãy bấm tạo mã mới trên máy tính.")
        ur = c.execute("SELECT id, name, email FROM users WHERE id=?", (row["user_id"],)).fetchone()
        if not ur:
            raise HTTPException(404, "Tài khoản không còn tồn tại.")
        sess = new_session(c, ur["id"], dev_label)
        c.execute("UPDATE qr_auth_challenges SET status='consumed' WHERE id=? AND status='pending'", (row["id"],))
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
    hub.broadcast_sync(f"qr_auth:{row['id']}", {"event": "claimed", "device_label": dev_label})
    return {"token": sess["token"], "user": {"id": ur["id"], "name": ur["name"], "email": ur["email"]}}


@app.post("/api/auth/qr/{cid}/cancel")
def qr_auth_cancel(cid: str, b: QrPollIn, c=Depends(conn)):
    row = c.execute("SELECT secret FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
    if row and secrets.compare_digest(row["secret"], b.secret):
        c.execute("UPDATE qr_auth_challenges SET status='cancelled', issued_token=NULL WHERE id=?", (cid,))
        hub.broadcast_sync(f"qr_auth:{cid}", {"event": "cancelled"})
    return {"ok": True}


# ---------- Kênh WebSocket Thời gian thực ----------


@app.websocket("/ws/election/{eid}")
async def ws_election(ws: WebSocket, eid: str, token: str = ""):
    db = _open_db()
    try:
        u = db.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (token.strip(),)).fetchone()
        e = db.execute("SELECT * FROM elections WHERE id=?", (eid,)).fetchone()
        if not u or not e:
            await ws.close(code=4401)
            return
        is_owner = e["owner"] == u["id"]
        init_payload = {
            "event": "connected",
            "election_id": eid,
            "status": status(e),
            "count": db.execute("SELECT COUNT(*) FROM registry WHERE election_id=?", (eid,)).fetchone()[0] if is_owner else None,
            "devices": _scan_devices_payload(db, eid) if (is_owner and e["type"] == "s") else None,
        }
    finally:
        db.close()

    channel = f"election:{eid}"
    await hub.connect(channel, ws)
    try:
        await ws.send_json(init_payload)
        while True:
            msg = await ws.receive_text()
            if msg == "ping":
                await ws.send_json({"event": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(channel, ws)


@app.websocket("/ws/scan-device/{did}")
async def ws_scan_device(ws: WebSocket, did: str, token: str = ""):
    db = _open_db()
    try:
        dev = db.execute("SELECT * FROM scan_devices WHERE id=? AND device_token=?", (did, token.strip())).fetchone()
        if not dev or dev["revoked"]:
            await ws.close(code=4401)
            return
        eid = dev["election_id"]
        e = db.execute("SELECT * FROM elections WHERE id=?", (eid,)).fetchone()
        if not e or status(e) == "closed":
            await ws.close(code=4409)
            return
        db.execute("UPDATE scan_devices SET last_seen_ts=? WHERE id=?", (time.time(), did))
    finally:
        db.close()

    channel = f"scan_device:{did}"
    await hub.connect(channel, ws)
    db2 = _open_db()
    try:
        await hub.broadcast(f"election:{eid}", {"event": "scan_device_update", "election_id": eid, "devices": _scan_devices_payload(db2, eid)})
    finally:
        db2.close()
    try:
        await ws.send_json({"event": "connected", "device_id": did, "election_id": eid})
        while True:
            msg = await ws.receive_text()
            if msg == "ping":
                await ws.send_json({"event": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(channel, ws)
        db3 = _open_db()
        try:
            await hub.broadcast(f"election:{eid}", {"event": "scan_device_update", "election_id": eid, "devices": _scan_devices_payload(db3, eid)})
        finally:
            db3.close()


@app.websocket("/ws/qr-auth/{cid}")
async def ws_qr_auth(ws: WebSocket, cid: str, secret: str = ""):
    db = _open_db()
    approved_token = None
    try:
        row = db.execute("SELECT * FROM qr_auth_challenges WHERE id=?", (cid,)).fetchone()
        if not row or not secrets.compare_digest(row["secret"], secret.strip()):
            await ws.close(code=4401)
            return
        if row["status"] == "approved" and row["issued_token"]:
            approved_token = row["issued_token"]
            db.execute("UPDATE qr_auth_challenges SET status='consumed', issued_token=NULL WHERE id=?", (cid,))
    finally:
        db.close()

    channel = f"qr_auth:{cid}"
    await hub.connect(channel, ws)
    try:
        if approved_token:
            await ws.send_json({"event": "approved", "token": approved_token})
            return
        await ws.send_json({"event": "waiting", "id": cid})
        while True:
            msg = await ws.receive_text()
            if msg == "ping":
                await ws.send_json({"event": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        hub.disconnect(channel, ws)


@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


app.mount("/", StaticFiles(directory=HERE / "static"), name="static")


startup_maintenance()   # đặt ở CUỐI file: cần mọi hàm ở trên đã được định nghĩa
