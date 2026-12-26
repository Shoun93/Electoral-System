"""Chạy trong election-server/:  python -m unittest discover -s tests -v   (cần fastapi, httpx)"""
import os, sys, tempfile, unittest
from datetime import datetime, timedelta

os.environ["KND_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from fastapi.testclient import TestClient  # noqa: E402
import main  # noqa: E402

cl = TestClient(main.app)
_n = [0]


def reg():
    _n[0] += 1
    r = cl.post("/api/register", json={"name": f"U{_n[0]}", "phone": f"0900000{_n[0]:03d}",
                                       "email": f"u{_n[0]}@x.vn", "password": "secret1"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def mk(h, start_offset=0):
    d = (datetime.now(main.TZ) + timedelta(days=start_offset)).date().isoformat()
    r = cl.post("/api/elections", headers=h, json={"name": "T", "type": "e", "start": d, "end": d,
                "desc": "", "cands": [["A", ""], ["B", ""]]})
    assert r.status_code == 200, r.text
    return r.json()


class T(unittest.TestCase):
    def test_flow(self):
        o, v = reg(), reg()
        e = mk(o)
        r = cl.post(f"/api/elections/{e['id']}/vote", headers=v, json={"choice": 1})
        self.assertEqual(r.status_code, 200)
        rc = r.json()["receipt"]
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/vote", headers=v, json={"choice": 0}).status_code, 409)
        self.assertEqual(cl.get(f"/api/elections/{e['id']}/results", headers=o).status_code, 403)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=v).status_code, 403)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=o).status_code, 200)
        res = cl.get(f"/api/elections/{e['id']}/results", headers=v).json()
        self.assertEqual([c["votes"] for c in res["counts"]], [0, 1])
        self.assertTrue(cl.get(f"/api/elections/{e['id']}/verify/{rc}", headers=v).json()["found"])
        self.assertFalse(cl.get(f"/api/elections/{e['id']}/verify/ZZZZZZZZZZ", headers=v).json()["found"])
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/vote", headers=reg(), json={"choice": 0}).status_code, 409)
        self.assertEqual(cl.delete(f"/api/elections/{e['id']}", headers=v).status_code, 403)   # chỉ người tạo xóa được
        self.assertEqual(cl.delete(f"/api/elections/{e['id']}", headers=o).status_code, 200)
        self.assertNotIn(e["id"], [x["id"] for x in cl.get("/api/elections", headers=o).json()])

    def test_not_open_yet(self):
        o = reg()
        e = mk(o, start_offset=2)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/vote", headers=o, json={"choice": 0}).status_code, 409)

    def test_bad_choice_and_auth(self):
        o = reg()
        e = mk(o)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/vote", headers=o, json={"choice": 5}).status_code, 422)
        self.assertEqual(cl.get("/api/elections").status_code, 401)

    def test_ballot_table_has_no_voter(self):
        cols = [r[1] for r in main.sqlite3.connect(main.DB_PATH).execute("PRAGMA table_info(ballots)")]
        self.assertEqual(cols, ["receipt", "election_id", "choice"])

    def test_close_empty_election(self):
        o = reg()
        e = mk(o)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=o).status_code, 200)
        res = cl.get(f"/api/elections/{e['id']}/results", headers=o).json()
        self.assertEqual(res["total"], 0)
        ch = cl.get(f"/api/elections/{e['id']}/chain", headers=o).json()
        self.assertTrue(ch["valid"] and ch["root_ok"])


@unittest.skipIf(main.scan is None, "chưa cài opencv-python-headless")
class ScanFlow(unittest.TestCase):
    def test_scan_flow(self):
        import base64, io
        import numpy as np
        import synth

        def du(im):
            b = io.BytesIO()
            im.save(b, "PNG")
            return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

        o = reg()
        d = datetime.now(main.TZ).date().isoformat()
        e = cl.post("/api/elections", headers=o, json={"name": "S", "type": "s", "start": d, "end": d, "desc": "", "cands": []}).json()
        tpl, boxes = synth.template(3, ["A", "B", "C"])
        r = cl.post(f"/api/elections/{e['id']}/scan/config", headers=o, json={"names": ["A", "B", "C"], "max": 1, "template": du(tpl)})
        self.assertEqual(r.status_code, 200, r.text)
        rng = np.random.default_rng(3)
        truth = ["valid", "blank", "multi_mark"]
        for i, lab in enumerate(truth):
            r = cl.post(f"/api/elections/{e['id']}/scan/images", headers=o, json={"name": f"{i}.png", "data": du(synth.make(lab, 3, 1, boxes, rng, tpl))})
            self.assertEqual(r.status_code, 200, r.text)
        dup = cl.post(f"/api/elections/{e['id']}/scan/images", headers=o, json={"name": "x.png", "data": du(tpl)})
        self.assertEqual(dup.status_code, 200)
        st = cl.get(f"/api/elections/{e['id']}/scan", headers=o).json()
        self.assertEqual(st["total"], 4)
        for p in st["pending"]:                      # xác minh các phiếu chờ bằng nhãn đúng
            lab = {"0.png": "valid", "1.png": "blank", "2.png": "multi_mark"}.get(p["fname"], "blank")
            cl.post(f"/api/scan/ballots/{p['id']}/review", headers=o, json={"label": lab, "marked": [0] if lab == "valid" else []})
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=reg()).status_code, 403)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=o).status_code, 200)
        res = cl.get(f"/api/elections/{e['id']}/results", headers=o).json()
        self.assertTrue(res["scan"])
        self.assertEqual(res["total"], 4)
        self.assertEqual(res["valid"], 1)
        self.assertEqual(res["invalid"].get("multi_mark"), 1)
        self.assertTrue(any(i["label"] == "multi_mark" and "tối đa" in i["why"] for i in res["invalid_list"]))
        ch = cl.get(f"/api/elections/{e['id']}/chain", headers=o).json()   # chuỗi khối: mỗi phiếu một block, có neo và block chốt
        self.assertTrue(ch["valid"] and ch["consistent"] and ch["root_ok"])
        self.assertGreaterEqual(ch["anchors"], 1)
        self.assertGreaterEqual(ch["blocks"], 4 + 2)
        self.assertTrue(cl.post(f"/api/elections/{e['id']}/chain/selftest", headers=o).json()["detected"])
        self.assertEqual(cl.get(f"/api/elections/{e['id']}/chain/batch", headers=o).json()["count"], 4)


@unittest.skipIf(main.scan is None, "chưa cài opencv-python-headless")
class CloseWithPending(unittest.TestCase):
    def test_invalidate_pending_on_close(self):
        import base64, io
        import numpy as np
        import synth
        du = lambda im: "data:image/png;base64," + base64.b64encode((lambda b: (im.save(b, "PNG"), b.getvalue())[1])(io.BytesIO())).decode()
        o = reg()
        d = datetime.now(main.TZ).date().isoformat()
        e = cl.post("/api/elections", headers=o, json={"name": "S2", "type": "s", "start": d, "end": d, "desc": "", "cands": []}).json()
        tpl, boxes = synth.template(5)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/scan/config", headers=o,
                                 json={"names": list("ABCDE"), "max": 3, "template": du(tpl)}).status_code, 200)
        rng = np.random.default_rng(5)
        for i in range(6):                       # nhiều phiếu "sai vị trí" thường chuyển sang chờ xác minh
            cl.post(f"/api/elections/{e['id']}/scan/images", headers=o,
                    json={"name": f"{i}.png", "data": du(synth.make("wrong_mark", 5, 3, boxes, rng, tpl))})
        pend = len(cl.get(f"/api/elections/{e['id']}/scan", headers=o).json()["pending"])
        if pend:
            self.assertEqual(cl.post(f"/api/elections/{e['id']}/close", headers=o).status_code, 409)
        self.assertEqual(cl.post(f"/api/elections/{e['id']}/close?invalidate_pending=1", headers=o).status_code, 200)
        res = cl.get(f"/api/elections/{e['id']}/results", headers=o).json()
        self.assertEqual(res["invalid"].get("unverified", 0), pend)
        ch = cl.get(f"/api/elections/{e['id']}/chain", headers=o).json()
        self.assertTrue(ch["valid"] and ch["consistent"] and ch["root_ok"])


if __name__ == "__main__":
    unittest.main()
