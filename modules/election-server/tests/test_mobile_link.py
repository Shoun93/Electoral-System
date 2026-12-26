"""Kiểm thử 3 luồng liên kết Điện thoại <-> Máy tính (REST + WebSocket + PWA)."""
import base64
import io
import os
import sys
import tempfile
import unittest
from datetime import datetime

os.environ["KND_DB"] = os.path.join(tempfile.mkdtemp(), "mobile_link.db")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from fastapi.testclient import TestClient  # noqa: E402
import main  # noqa: E402

cl = TestClient(main.app)
_seq = [0]


def reg(ua="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0"):
    _seq[0] += 1
    r = cl.post(
        "/api/register",
        headers={"User-Agent": ua},
        json={
            "name": f"User {_seq[0]}",
            "phone": f"0911000{_seq[0]:03d}",
            "email": f"m{_seq[0]}@knd.vn",
            "password": "password123",
        },
    )
    assert r.status_code == 200, r.text
    tok = r.json()["token"]
    return tok, {"Authorization": "Bearer " + tok}


class MobileLinkTests(unittest.TestCase):
    def test_network_and_pwa_assets(self):
        r = cl.get("/api/system/network")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn("lan_ips", body)
        self.assertIn("suggested_origins", body)
        self.assertIn("is_https", body)

        for path in ("/", "/manifest.json", "/sw.js", "/qr.js", "/link.js", "/icons/icon.svg"):
            resp = cl.get(path)
            self.assertEqual(resp.status_code, 200, path)

    def test_electronic_realtime_websocket(self):
        otok, oh = reg()
        _, vh = reg("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/604.1")
        today = datetime.now(main.TZ).date().isoformat()
        el = cl.post(
            "/api/elections",
            headers=oh,
            json={"name": "Bau cu QR", "type": "e", "start": today, "end": today, "desc": "", "cands": [["An", ""], ["Binh", ""]]},
        ).json()

        with cl.websocket_connect(f"/ws/election/{el['id']}?token={otok}") as ws:
            hello = ws.receive_json()
            self.assertEqual(hello["event"], "connected")
            self.assertEqual(hello["count"], 0)

            vr = cl.post(f"/api/elections/{el['id']}/vote", headers=vh, json={"choice": 1})
            self.assertEqual(vr.status_code, 200)

            ev = ws.receive_json()
            self.assertEqual(ev["event"], "vote_count")
            self.assertEqual(ev["count"], 1)
            # Đảm bảo không lộ lựa chọn của cử tri qua kênh realtime
            self.assertNotIn("choice", ev)

            cr = cl.post(f"/api/elections/{el['id']}/close", headers=oh)
            self.assertEqual(cr.status_code, 200)
            ev2 = ws.receive_json()
            self.assertEqual(ev2["event"], "election_closed")
            self.assertEqual(ev2["root"], cr.json()["root"])

    def test_qr_auth_two_way_and_session_management(self):
        # 1. Chiều A: Điện thoại đã đăng nhập xác nhận cho Máy tính (kiểu Zalo Web)
        phone_tok, phone_h = reg("Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1")
        ch = cl.post(
            "/api/auth/qr/create",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edg/126.0"},
            json={"direction": "to_desktop"},
        )
        self.assertEqual(ch.status_code, 200, ch.text)
        cid, secret = ch.json()["id"], ch.json()["secret"]

        info = cl.get(f"/api/auth/qr/{cid}").json()
        self.assertEqual(info["status"], "pending")
        self.assertIn("Edge", info["requester_info"])

        # Trước khi approve, poll trả pending
        p0 = cl.post(f"/api/auth/qr/{cid}/poll", json={"secret": secret}).json()
        self.assertEqual(p0["status"], "pending")

        ap = cl.post(f"/api/auth/qr/{cid}/approve", headers=phone_h)
        self.assertEqual(ap.status_code, 200, ap.text)

        # Máy tính lấy token (chỉ 1 lần duy nhất)
        p1 = cl.post(f"/api/auth/qr/{cid}/poll", json={"secret": secret}).json()
        self.assertEqual(p1["status"], "approved")
        desk_tok = p1["token"]
        self.assertNotEqual(desk_tok, phone_tok)

        p2 = cl.post(f"/api/auth/qr/{cid}/poll", json={"secret": secret}).json()
        self.assertEqual(p2["status"], "consumed")
        self.assertNotIn("token", p2)

        desk_h = {"Authorization": "Bearer " + desk_tok}
        me_phone = cl.get("/api/me", headers=phone_h).json()
        me_desk = cl.get("/api/me", headers=desk_h).json()
        self.assertEqual(me_phone["id"], me_desk["id"])

        # 2. Chiều B: Máy tính tạo QR chuyển phiên 1 lần sang Điện thoại khác
        ho = cl.post("/api/auth/qr/create", headers=desk_h, json={"direction": "to_mobile"})
        self.assertEqual(ho.status_code, 200, ho.text)
        hid, hsec = ho.json()["id"], ho.json()["secret"]

        claim = cl.post(
            f"/api/auth/qr/{hid}/claim",
            headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/126.0 Mobile"},
            json={"secret": hsec},
        )
        self.assertEqual(claim.status_code, 200, claim.text)
        mobile2_tok = claim.json()["token"]
        self.assertEqual(claim.json()["user"]["id"], me_desk["id"])

        # Dùng lần 2 phải bị từ chối
        self.assertEqual(cl.post(f"/api/auth/qr/{hid}/claim", json={"secret": hsec}).status_code, 409)

        # 2b. Chiều B bằng mã nhanh 6 ký tự (short_code)
        ho2 = cl.post("/api/auth/qr/create", headers=desk_h, json={"direction": "to_mobile"})
        self.assertEqual(ho2.status_code, 200)
        sc = ho2.json()["short_code"]
        self.assertEqual(len(sc), 6)
        cc = cl.post("/api/auth/qr/claim-code", json={"code": sc})
        self.assertEqual(cc.status_code, 200, cc.text)
        self.assertEqual(cc.json()["user"]["id"], me_desk["id"])
        # Mã 6 ký tự chỉ dùng 1 lần
        self.assertEqual(cl.post("/api/auth/qr/claim-code", json={"code": sc}).status_code, 409)

        # 3. Quản lý danh sách phiên thiết bị & đăng xuất từ xa
        sess = cl.get("/api/sessions", headers=desk_h).json()
        self.assertEqual(len(sess), 4)
        self.assertEqual(sum(1 for s in sess if s["current"]), 1)

        rv = cl.delete("/api/sessions/others", headers=desk_h)
        self.assertEqual(rv.status_code, 200)
        self.assertEqual(rv.json()["revoked"], 3)

        # Phiên máy tính vẫn sống, các phiên điện thoại kia đã bị đăng xuất
        self.assertEqual(cl.get("/api/me", headers=desk_h).status_code, 200)
        self.assertEqual(cl.get("/api/me", headers=phone_h).status_code, 401)
        self.assertEqual(cl.get("/api/me", headers={"Authorization": "Bearer " + mobile2_tok}).status_code, 401)

    @unittest.skipIf(main.scan is None, "chưa cài opencv-python-headless")
    def test_qr_image_decode_endpoint(self):
        import cv2
        import numpy as np

        # Sinh ảnh QR chuẩn bằng OpenCV QRCodeEncoder rồi test /api/qr/decode
        sample = "http://192.168.1.2:8000/?handoff=QR-1234567890&s=abcDEF123456"
        enc = cv2.QRCodeEncoder_create()
        mat = enc.encode(sample)
        padded = cv2.copyMakeBorder(mat, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
        img = cv2.resize(padded, (360, 360), interpolation=cv2.INTER_NEAREST)
        ok, buf = cv2.imencode(".png", img)
        self.assertTrue(ok)

        res = cl.post("/api/qr/decode", content=buf.tobytes(), headers={"Content-Type": "application/octet-stream"})
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.json()["text"], sample)

        # Ảnh trắng không có QR phải trả 422
        blank = np.full((200, 200, 3), 255, dtype=np.uint8)
        _, bbuf = cv2.imencode(".png", blank)
        bad = cl.post("/api/qr/decode", content=bbuf.tobytes(), headers={"Content-Type": "application/octet-stream"})
        self.assertEqual(bad.status_code, 422)

    @unittest.skipIf(main.scan is None, "chưa cài opencv-python-headless")
    def test_scan_pairing_multi_device_and_revocation(self):
        import numpy as np
        import synth

        def to_png_bytes(im):
            b = io.BytesIO()
            im.save(b, "PNG")
            return b.getvalue()

        def to_data_url(im):
            return "data:image/png;base64," + base64.b64encode(to_png_bytes(im)).decode()

        otok, oh = reg()
        today = datetime.now(main.TZ).date().isoformat()
        el = cl.post(
            "/api/elections",
            headers=oh,
            json={"name": "Quet giay QR", "type": "s", "start": today, "end": today, "desc": "", "cands": []},
        ).json()
        eid = el["id"]

        # Chưa cấu hình mẫu thì không tạo pairing được
        self.assertEqual(cl.post(f"/api/elections/{eid}/scan/pairing", headers=oh).status_code, 409)

        tpl, boxes = synth.template(3, ["A", "B", "C"])
        cfg = cl.post(
            f"/api/elections/{eid}/scan/config",
            headers=oh,
            json={"names": ["A", "B", "C"], "max": 1, "template": to_data_url(tpl)},
        )
        self.assertEqual(cfg.status_code, 200, cfg.text)

        # Tạo QR ghép nối trên máy tính
        pair = cl.post(f"/api/elections/{eid}/scan/pairing", headers=oh)
        self.assertEqual(pair.status_code, 200, pair.text)
        ptok = pair.json()["pairing_token"]

        # 2 điện thoại cùng ghép nối mà không cần đăng nhập
        d1 = cl.post("/api/scan/remote/join", json={"pairing_token": ptok, "label": "iPhone Tổ 1"}).json()
        d2 = cl.post("/api/scan/remote/join", json={"pairing_token": ptok, "label": "Android Tổ 2"}).json()
        self.assertNotEqual(d1["device_token"], d2["device_token"])
        self.assertGreater(d1["template_ratio"], 0.5)

        h1 = {"X-Scan-Device-Token": d1["device_token"]}
        h2 = {"X-Scan-Device-Token": d2["device_token"]}

        # Đặc quyền tối thiểu: device_token không được truy cập API tài khoản / đóng bầu cử
        self.assertEqual(cl.get("/api/elections", headers={"Authorization": "Bearer " + d1["device_token"]}).status_code, 401)
        self.assertEqual(cl.post(f"/api/elections/{eid}/close", headers={"Authorization": "Bearer " + d1["device_token"]}).status_code, 401)

        rng = np.random.default_rng(7)
        img1 = to_png_bytes(synth.make("valid", 3, 1, boxes, rng, tpl))
        img2 = to_png_bytes(synth.make("blank", 3, 1, boxes, rng, tpl))

        # Kết nối WebSocket thiết bị 1 -> kiểm tra trạng thái online và upload ảnh
        with cl.websocket_connect(f"/ws/scan-device/{d1['device_id']}?token={d1['device_token']}") as ws1:
            self.assertEqual(ws1.receive_json()["event"], "connected")
            devs = cl.get(f"/api/elections/{eid}/scan/devices", headers=oh).json()["devices"]
            by_id = {x["id"]: x for x in devs}
            self.assertTrue(by_id[d1["device_id"]]["online"])
            self.assertFalse(by_id[d2["device_id"]]["online"])

            u1 = cl.post("/api/scan/remote/upload?name=p1.png", headers=h1, content=img1)
            self.assertEqual(u1.status_code, 200, u1.text)
            self.assertFalse(u1.json()["duplicate"])
            self.assertEqual(u1.json()["uploaded_count"], 1)

            # Gửi trùng phải được phát hiện
            u1_dup = cl.post("/api/scan/remote/upload?name=p1_dup.png", headers=h1, content=img1)
            self.assertTrue(u1_dup.json()["duplicate"])

            # Ngắt riêng thiết bị 1 từ máy tính -> thiết bị 1 nhận sự kiện revoked qua WS
            k = cl.delete(f"/api/elections/{eid}/scan/devices/{d1['device_id']}", headers=oh)
            self.assertEqual(k.status_code, 200)
            rev_ev = ws1.receive_json()
            self.assertEqual(rev_ev["event"], "revoked")

        # Thiết bị 1 bị chặn upload, thiết bị 2 vẫn chụp gửi bình thường
        self.assertEqual(cl.post("/api/scan/remote/upload?name=x.png", headers=h1, content=img2).status_code, 401)
        u2 = cl.post("/api/scan/remote/upload?name=p2.png", headers=h2, content=img2)
        self.assertEqual(u2.status_code, 200, u2.text)
        self.assertEqual(u2.json()["uploaded_count"], 1)

        # Thu hồi toàn bộ QR -> thiết bị 2 cũng bị ngắt, QR cũ không join được nữa
        rv_all = cl.delete(f"/api/elections/{eid}/scan/pairing", headers=oh)
        self.assertEqual(rv_all.status_code, 200)
        self.assertEqual(cl.post("/api/scan/remote/upload?name=y.png", headers=h2, content=img2).status_code, 401)
        self.assertEqual(cl.post("/api/scan/remote/join", json={"pairing_token": ptok}).status_code, 401)

        # Kiểm tra blockchain sâu vẫn khớp 100% với 2 ảnh chụp từ điện thoại
        ch = cl.get(f"/api/elections/{eid}/chain?deep=1", headers=oh).json()
        self.assertTrue(ch["valid"] and ch["consistent"])
        self.assertGreaterEqual(ch["blocks"], 4)


if __name__ == "__main__":
    unittest.main()
