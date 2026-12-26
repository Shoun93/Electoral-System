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

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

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

APP_VERSION = "v3-chain-engine"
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
CREATE INDEX IF NOT EXISTS idx_sb_election ON scan_ballots(election_id, final_label);
"""
_ready = set()


def conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, isolation_level=None, timeout=10, check_same_thread=False)
    c.row_factory = sqlite3.Row
    if str(DB_PATH) not in _ready:
        c.executescript(SCHEMA)
        try:
            c.execute("ALTER TABLE scan_ballots ADD COLUMN engine TEXT")
        except sqlite3.OperationalError:
            pass
        # Ảnh nằm riêng một bảng để sửa nhãn một phiếu không phải ghi lại cả ảnh 1 MB. Chuyển ảnh của bản cũ sang bảng mới (một lần).
        c.execute("BEGIN IMMEDIATE")
        c.execute("INSERT OR IGNORE INTO scan_images SELECT id, img FROM scan_ballots WHERE length(img) > 0")
        c.execute("UPDATE scan_ballots SET img = x'' WHERE length(img) > 0")
        c.execute("COMMIT")
        _ready.add(str(DB_PATH))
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
    row = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (tok,)).fetchone()
    if not row:
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    return row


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


@app.exception_handler(Exception)
async def on_error(request, exc):
    """Trả về thông báo lỗi đọc được cho giao diện thay vì "500" trống; traceback vẫn in ở cửa sổ máy chủ."""
    _log.error("Lỗi không xử lý: %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": f"Lỗi máy chủ ({type(exc).__name__}): {exc}"})


def new_session(c, uid):
    tok = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sessions VALUES(?,?)", (tok, uid))
    return {"token": tok}


@app.post("/api/register")
def register(b: RegisterIn, c=Depends(conn)):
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
    return new_session(c, uid)


@app.post("/api/login")
def login(b: LoginIn, c=Depends(conn)):
    k = b.id.strip().lower()
    row = c.execute("SELECT * FROM users WHERE email=? OR phone=?", (k, k)).fetchone()
    if not row or not secrets.compare_digest(row["pw"], hash_pw(b.password, row["salt"])):
        raise HTTPException(401, "Sai tài khoản hoặc mật khẩu.")
    return new_session(c, row["id"])


@app.get("/api/me")
def me(u=Depends(user)):
    return {"id": u["id"], "name": u["name"], "email": u["email"]}


def status(e):
    if e["type"] == "s":      # kiểm phiếu giấy diễn ra SAU ngày bỏ phiếu: chỉ đóng khi người tạo đóng, không đóng theo ngày
        return "closed" if e["closed"] else "open"
    now = time.time()
    return "closed" if e["closed"] or now > e["end_ts"] else ("soon" if now < e["start_ts"] else "open")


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
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise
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
        for t in ("scan_cfg", "chain_blocks", "ballots", "registry"):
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
    if status(e) != "closed":
        raise HTTPException(409, "Chỉ xóa được cuộc bầu cử đã kết thúc. Hãy đóng cuộc bầu cử trước.")
    freed = c.execute("SELECT COALESCE(SUM(LENGTH(i.img)), 0) FROM scan_images i JOIN scan_ballots b ON b.id = i.ballot_id "
                      "WHERE b.election_id=?", (eid,)).fetchone()[0]
    c.execute("BEGIN IMMEDIATE")
    try:
        for t in ("scan_cfg", "chain_blocks", "ballots", "registry"):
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
    return {"root": finalize(c, get(c, eid))}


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
    return {"duplicate": False, "label": r["label"], "pending": r["pending"]}


@app.post("/api/elections/{eid}/scan/images")
def scan_image(eid: str, b: ScanImgIn, u=Depends(user), c=Depends(conn)):
    e = scan_owner(c, eid, u)
    if status(e) == "closed":
        raise HTTPException(409, "Cuộc bầu cử đã được đóng nên không tải thêm phiếu được.")
    tpl, boxes, mx = cfg_of(c, eid)
    return ingest(c, eid, tpl, boxes, mx, b.name, from_data_url(b.data))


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
    return await run_in_threadpool(handle_upload, eid, name[:200], data, u, c)


def invalid_list(c, eid, mx):
    out = []
    for r in c.execute("SELECT id, fname, final_label, final_marked, reviewer, label FROM scan_ballots "
                       "WHERE election_id=? AND final_label IS NOT NULL AND final_label!='valid' ORDER BY id LIMIT 1000", (eid,)):
        out.append({"id": r["id"], "fname": r["fname"], "label": r["final_label"],
                    "why": explain(r["final_label"], json.loads(r["final_marked"] or "[]"), mx)
                   + (f" (hệ thống đã gợi ý: {LABEL_VI.get(r['label'], r['label'])})" if r["final_label"] == "unverified" else ""),
                    "by": r["reviewer"]})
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


@app.get("/")
def index():
    return FileResponse(HERE / "static" / "index.html")


app.mount("/", StaticFiles(directory=HERE / "static"), name="static")


startup_maintenance()   # đặt ở CUỐI file: cần mọi hàm ở trên đã được định nghĩa
