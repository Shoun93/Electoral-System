"""A02 (A-AC-02): kết quả đầu ra không cho nối một dòng với ảnh gốc hoặc với dòng của file khác.

Mức Integration với mô hình giả và dữ liệu giả: không huấn luyện, không OOF thật. T-XA-04 và T-XA-12 không chạy vì
không có file metrics nào được xuất (PD-32). Đạt các test này không phải bằng chứng về bí mật lá phiếu."""
import contextlib
import csv
import hashlib
import io
import itertools
import json
import os
import random
import re
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np

from test_wiring import ANY_QUALITY, PipelineCase, PredictCase, main, predict, three, tree

import commitment as cm
import fabric_integration as fi
import merkle
import opening_store as opstore
import privacy
from platform_support import SYMLINKS

N_TRAIN, N_TEST = 300, 200                                            # sau khi tách validation còn >= 200 dòng train
FORBIDDEN_FIELDS = {"file", "filename", "path", "group_id", "groups", "row", "row_index", "name", "cccd", "dob",
                    "ngay_sinh", "voter_id", "ballot_id"}


class FakeModel:
    """Độ tin cậy lấy thẳng từ đặc trưng 0, khác nhau ở mọi dòng, nên mỗi dòng đầu ra khớp đúng một ảnh."""

    def predict_proba(self, H):
        proba = np.zeros((len(H), 5))
        proba += (1 - H[:, :1]) / 4
        proba[np.arange(len(H)), H[:, 1].astype(int)] = H[:, 0]
        return proba

    def predict(self, H):
        return self.predict_proba(H).argmax(1)

    def leaf_size(self, H):
        return np.full(len(H), 100)


def values(obj):
    """Mọi giá trị đơn trong một JSON."""
    if isinstance(obj, dict):
        return [v for item in obj.values() for v in values(item)]
    if isinstance(obj, list):
        return [v for item in obj for v in values(item)]
    return [obj]


def fields(obj):
    if isinstance(obj, dict):
        return set(obj).union(*map(fields, obj.values()))
    return set().union(*map(fields, obj)) if isinstance(obj, list) else set()


def read_json(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return json.load(f)


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class FakeRunCase(PipelineCase):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.raw)
        os.makedirs(self.raw)
        self.use_order(range(N_TRAIN + N_TEST))
        self.stubs.update(train_baselines=lambda F, y: {}, oof_c45=self.fake_oof, train_c45=self.fake_train,
                          train_cnn=self.fake_cnn)
        self.cfg["hashchain"] = {"difficulty": 1}

    def use_order(self, order):
        """Dữ liệu đầu vào theo thứ tự cho trước; nội dung của từng ảnh không đổi."""
        order = np.array(order)
        n = len(order)
        self.names = np.array([f"PHIEU_RIENG_{i:04d}.png" for i in range(n)])[order]
        self.conf = 0.9001 - order * 0.001                            # dưới 0.5 thì phiếu chờ duyệt
        label = order % 5
        for name in self.names:
            with open(os.path.join(self.raw, name), "wb") as f:
                f.write(name[::-1].encode())
        with open(self.cfg["data"]["labels_csv"], "w", encoding="utf-8") as f:
            f.write("file,n_strays\n" + "".join(f"{name},{i % 2}\n" for name, i in zip(self.names, order)))
        self.load_dataset.return_value = {
            "X": np.zeros((n, 2, 2), np.float32), "F": np.column_stack([self.conf, label, np.zeros((n, 6))]),
            "C": np.zeros((n, 5, 2, 2), np.float32), "M": np.zeros((n, 5), int), "y": label, "files": self.names,
            "groups": np.array([f"NHOM_RIENG_{i // 5}" for i in order]),
            "split": np.where(order < N_TRAIN, "train", "test")}
        self.test_rows = np.flatnonzero(order >= N_TRAIN)

    @staticmethod
    def fake_cnn(*args, cfg=None, **kwargs):
        with open(cfg["history_path"], "w", encoding="utf-8") as f:      # như train_cnn thật
            json.dump({"evaluation_label": privacy.EVALUATION_LABEL}, f)

    @staticmethod
    def fake_oof(H, y, groups, hp, seed=42, splits=None):
        return FakeModel().predict_proba(H), FakeModel().leaf_size(H)

    @staticmethod
    def fake_train(*args, model_dir=None, **kwargs):
        if model_dir:
            with open(os.path.join(model_dir, "hybrid_c45.json"), "wb") as f:
                f.write(b"{}")
        return FakeModel()

    def run_main(self):
        """Chạy main() giả. Ghi lại entries theo thứ tự đầu vào: đó là sự thật mà chỉ test biết."""
        out, err = io.StringIO(), io.StringIO()
        with self.pipeline(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(opstore, "write_store", wraps=opstore.write_store) as spy:
            main.main()
            self.run_dir = predict.mf.latest_run_dir(self.results)
        self.printed = out.getvalue() + err.getvalue()
        self.entries, self.run_id, _ = spy.call_args.args
        self.commits = [cm.commit_hash(bytes.fromhex(e["salt"]), e["pseudo_id"], e["pred"], e["conf"],
                                       e["image_sha256"]) for e in self.entries]
        self.batch = read_json(self.run_dir, "fabric_batch.json")
        return self.run_dir

    def read_store(self):
        with mock.patch.dict(os.environ, self.env):
            return opstore.read_store(*opstore.store_paths(self.secrets, self.run_id), self.run_id)

    def export(self):
        return privacy.export_shareable(self.run_dir, os.path.join(self.dir, f"export-{self.run_id}"))

    def positions(self):
        """Vị trí đầu vào của phiếu ở từng dòng, cho mỗi file theo bản ghi của Observed Test."""
        by_conf = {e["conf"]: k for k, e in enumerate(self.entries)}
        by_commit = {c: k for k, c in enumerate(self.commits)}
        chain = [b["data"]["commit"] for b in read_json(self.run_dir, "hashchain.json") if "commit" in b["data"]]
        return {"predictions.csv": [by_conf[f"{float(r['confidence']):.4f}"]
                                    for r in read_rows(os.path.join(self.run_dir, "predictions.csv"))],
                "hashchain.json": [by_commit[c] for c in chain],
                "fabric_batch.json": [by_commit[c] for c in self.batch["refs"]],
                "opening store": [by_conf[e["conf"]] for e in self.read_store()],
                "input": list(range(N_TEST))}


class TestRunOutputs(FakeRunCase):
    def test_t_sec_02_t_priv_02_t_priv_08_independent_orders(self):
        runs = []
        for _ in range(3):          # lượt đầu chỉ để nạp import muộn: torch gọi uuid4 lúc import, lấy byte của nguồn có hạt giống
            rng = random.Random(20261223)
            with mock.patch("os.urandom", side_effect=rng.randbytes) as salts, \
                    mock.patch("random._urandom", side_effect=rng.randbytes) as orders:
                self.run_main()
                self.assertGreaterEqual(salts.call_count, 2 * N_TEST)
                self.assertGreaterEqual(orders.call_count, N_TEST)
            runs.append((self.positions(), [r["conf_c45"] for r in read_rows(os.path.join(self.run_dir, "oof_predictions.csv"))]))
            for folder in (self.results, self.secrets):                 # các lượt có cùng run_id
                os.rename(folder, f"{folder}-{len(runs)}")
        self.assertEqual(runs[1], runs[2])                              # cùng hạt giống của test thì cùng kết quả
        self.run_dir = self.run_dir.replace(self.results, self.results + "-3", 1)
        files = runs[2][0]
        self.assertEqual({len(p) for p in files.values()}, {N_TEST})
        train_rows = read_rows(os.path.join(self.run_dir, "oof_predictions.csv"))
        self.assertGreaterEqual(len(train_rows), 200)
        order = {f"{c:.4f}": k for k, c in enumerate(self.conf)}
        oof = [order[f"{float(r['conf_c45']):.4f}"] for r in train_rows]
        pairs = [(a, b, files[a], files[b]) for a, b in itertools.combinations(files, 2)]
        pairs.append(("oof_predictions.csv", "train input", oof, sorted(oof)))
        self.assertEqual(len(pairs), 11)
        for a, b, left, right in pairs:
            with self.subTest(f"{a} × {b}"):
                self.assertEqual(sorted(left), sorted(right))
                self.assertLessEqual(sum(x == y for x, y in zip(left, right)), 8)
                rho = np.corrcoef(np.argsort(left), np.argsort(right))[0, 1]
                self.assertLessEqual(abs(rho), 0.35)
        self.assertEqual(self.batch["refs"], sorted(self.commits))

    def test_t_xa_13_run_output_is_the_same_for_other_boxes(self):
        texts, marks = [], self.stubs["oof_mark_probs"]
        for order in ([.81, .04, .77, .05, .06], [.04, .81, .05, .77, .06]):
            self.stubs["predict_marks_ensemble"] = lambda m, C: three(np.tile(order, (len(C), 1)))
            self.stubs["oof_mark_probs"] = lambda C, M, **k: (three(np.tile(order, (len(C), 1))), marks(C, M, **k)[1])
            self.run_main()
            with open(os.path.join(self.run_dir, "log.txt"), encoding="utf-8") as f:
                text = (self.printed + f.read()).replace(self.run_id, "RUN")
            # Thời gian mỗi bước phụ thuộc máy chạy, không phụ thuộc ô nào được đánh dấu: chỉ thay con số đó.
            text, n = re.subn(r"(?m)^(\[bước\] .+: xong sau )\d+\.\d( s)$", r"\g<1>T\2", text)
            self.assertGreater(n, 0)            # đổi định dạng dòng thì phải sửa lại mẫu trên
            texts.append(text)
            os.rename(self.results, f"{self.results}-{len(texts)}")
        self.assertEqual(*texts)

    def test_t_xa_11_order_does_not_come_from_the_seed(self):
        seen = []
        for _ in range(2):
            random.seed(0)
            np.random.seed(0)
            self.run_main()
            seen.append(self.positions())
            seen[-1]["oof"] = [r["conf_c45"] for r in read_rows(os.path.join(self.run_dir, "oof_predictions.csv"))]
        self.assertEqual(sorted(seen[0]["oof"]), sorted(seen[1]["oof"]))
        for name in ("predictions.csv", "hashchain.json", "opening store", "oof"):
            self.assertNotEqual(seen[0][name], seen[1][name], name)

    def test_t_xa_03_t_xa_10_batch_does_not_depend_on_input_order(self):
        """Mỗi ảnh có pseudo_id và salt cố định trong test, nên khác biệt duy nhất là thứ tự đầu vào."""
        texts = []
        for order in (range(N_TRAIN + N_TEST), range(N_TRAIN + N_TEST - 1, -1, -1)):
            self.use_order(order)
            digests = [hashlib.sha256(name.encode()) for name in self.names[self.test_rows]]
            with mock.patch.object(cm, "new_pseudo_id", side_effect=[d.hexdigest()[:32] for d in digests]), \
                    mock.patch.object(cm, "new_salt", side_effect=[d.digest() for d in digests]):
                self.run_main()
            out = self.export()
            with open(os.path.join(out, "fabric_batch.json"), "rb") as f:
                texts.append(f.read())
        self.assertEqual(texts[0], texts[1])
        refs = self.batch["refs"]
        self.assertEqual(refs, sorted(refs))
        root = merkle.root(refs)
        self.assertEqual(self.batch["expected_root_local_only"], root)
        self.assertTrue(self.batch["batch_id"].endswith("-" + root[:16]))
        self.assertNotEqual(merkle.root(self.commits), root)          # gốc theo thứ tự đầu vào là gốc khác
        registered = fi.build_register_expected_ballots_args(self.batch["set_id"], refs)
        self.assertEqual(json.loads(registered["args"][1]), refs)

    def test_no_source_identifier_in_any_output(self):
        """T-SEC-01, T-SEC-03, T-SEC-05, T-PRIV-06, T-PRIV-07, T-XA-08, T-XA-13."""
        self.run_main()
        export = self.export()
        sources = [*self.names, "PHIEU_RIENG", "NHOM_RIENG", self.raw]
        texts = {"stdout": self.printed, "opening store": json.dumps(self.read_store())}
        for top in (self.results, self.secrets, export):
            for path in tree(top)[1]:
                if path.endswith(".npz"):
                    with np.load(path) as arrays:
                        texts[path] = " ".join([*arrays.files, *(str(v) for a in arrays.values() if a.dtype.kind in "US"
                                                                 for v in np.ravel(a))])
                else:
                    with open(path, encoding="utf-8", errors="replace") as f:     # .pt: tên nằm nguyên trong pickle
                        texts[path] = f.read()
        for path, text in texts.items():
            with self.subTest(os.path.basename(path)):
                self.assertFalse([s for s in sources if s in text])
                if path.endswith(".json"):
                    self.assertEqual(fields(json.loads(text)) & FORBIDDEN_FIELDS, set())
                if path.endswith(".csv"):
                    self.assertEqual(set(next(csv.reader(io.StringIO(text)))) & (FORBIDDEN_FIELDS | {"pseudo_id"}), set())
                    self.assertEqual({r["evaluation_label"] for r in read_rows(path)}, {privacy.EVALUATION_LABEL})
        records = [e[k] for e in self.entries for k in ("pseudo_id", "salt", "image_sha256")]
        for path in ("stdout", os.path.join(self.run_dir, "log.txt")):
            self.assertFalse([v for v in records + self.commits + [e["conf"] for e in self.entries] if v in texts[path]])
            self.assertNotIn("đại biểu", texts[path])
        chain = texts[os.path.join(self.run_dir, "hashchain.json")]
        self.assertFalse([v for v in records if v in chain])
        self.assertEqual(fields(json.loads(chain)) & {"pred", "conf", "image_sha256", "pseudo_id"}, set())

    def test_failed_privacy_audit_stops_the_run_before_any_ballot_file(self):
        with mock.patch.object(privacy, "audit_run_privacy", side_effect=privacy.UnlinkabilityViolationError), \
                self.assertRaises(privacy.UnlinkabilityViolationError):
            self.run_main()
        names = [os.path.basename(p) for top in (self.results, self.secrets) for p in tree(top)[1]]
        self.assertFalse({"fabric_batch.json", "hashchain.json", "manifest.json", opstore.DATA_NAME} & set(names))

    def test_t_xa_16_t_os_12_every_ref_opens_from_the_store(self):
        self.run_main()
        reopened = [cm.commit_hash(bytes.fromhex(e["salt"]), e["pseudo_id"], e["pred"], float(e["conf"]),
                                   e["image_sha256"]) for e in self.read_store()]
        self.assertEqual(sorted(reopened), self.batch["refs"])
        manifest = read_json(self.run_dir, "manifest.json")
        store, _ = opstore.store_paths(self.secrets, self.run_id)
        self.assertEqual(manifest["opening_store_sha256"], predict.mf.file_sha256(store))
        self.assertFalse([n for n in manifest["artifacts"] if "salt" in n or "dek" in n or "store" in n])
        self.assertEqual(sorted(os.listdir(self.export())), ["export_manifest.json", "fabric_batch.json"])

    def test_results_carry_the_synthetic_label(self):
        """Quyết định PM 2026-12-23 13:36."""
        label = "đánh giá kỹ thuật trên dữ liệu giả lập"
        self.run_main()
        self.assertIn(label, self.printed)
        with open(os.path.join(self.run_dir, "log.txt"), encoding="utf-8") as f:
            self.assertIn(label, f.read())
        for obj in (read_json(self.run_dir, "metrics.json"), read_json(self.run_dir, "manifest.json"),
                    read_json(self.results, "metrics_log.json")[-1], read_json(self.export(), "export_manifest.json")):
            self.assertEqual(obj["evaluation_label"], label)
        self.assertEqual(read_json(self.run_dir, "hashchain.json")[1]["data"]["evaluation_label"], label)


class TestExport(FakeRunCase):
    def setUp(self):
        super().setUp()
        self.run_main()

    def test_t_xa_01_t_xa_05_t_xa_07_t_priv_03_t_priv_04_allowlist(self):
        out = self.export()
        batch, manifest = read_json(out, "fabric_batch.json"), read_json(out, "export_manifest.json")
        self.assertEqual(set(batch), {"schema_version", "batch_id", "set_id", "refs", "count", "expected_root_local_only"})
        self.assertEqual(set(manifest), {"schema_version", "evaluation_label", "files"})
        self.assertEqual(manifest["files"], {"fabric_batch.json": predict.mf.file_sha256(os.path.join(out, "fabric_batch.json"))})
        text = json.dumps([batch, manifest]).lower()
        for k, entry in enumerate(self.entries):
            image = os.path.join(self.raw, self.names[self.test_rows[k]])
            self.assertEqual(entry["image_sha256"], predict.mf.file_sha256(image))
            for value in (entry["image_sha256"], entry["pseudo_id"], entry["salt"], entry["conf"]):
                self.assertNotIn(value, text)
        for name in self.names:                                         # gồm cả ảnh train
            for value in (name, os.path.splitext(name)[0], predict.mf.file_sha256(os.path.join(self.raw, name))):
                self.assertNotIn(value.lower(), text)
        schema = read_json(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "docs", "contracts",
                           "fabric_batch.schema.json")
        self.assertIn("RecordBallot submissions follow commitment order, never input order", schema["description"])

    def test_t_xa_02_t_xa_06_no_join_beyond_the_commitment(self):
        out = self.export()
        ledger = [{"pseudoID": e["pseudo_id"], "commit": c} for e, c in zip(self.entries, self.commits)]
        sets = {name: set(map(str, values(read_json(out, name)))) for name in sorted(os.listdir(out))}
        sets["ledger"] = set(values(ledger))
        joins = {(a, b): sets[a] & sets[b] for a, b in itertools.combinations(sets, 2)}
        self.assertEqual(joins, {("export_manifest.json", "fabric_batch.json"): {"1"},          # schema_version
                                 ("export_manifest.json", "ledger"): set(),
                                 ("fabric_batch.json", "ledger"): set(self.commits)})

    def test_t_xa_09_audit_evidence_stays_in_place(self):
        def snapshot():
            return {p: predict.mf.file_sha256(p) for top in (self.results, self.secrets) for p in tree(top)[1]}
        before = snapshot()
        self.export()
        self.assertEqual(snapshot(), before)

    def assert_not_exported(self, error=privacy.PrivacyPolicyError):
        with self.assertRaises(error):
            self.export()
        self.assertFalse([n for n in os.listdir(self.dir) if n.startswith("export")])

    def test_bad_runs_are_not_exported(self):
        path = os.path.join(self.run_dir, "fabric_batch.json")
        manifest_path = os.path.join(self.run_dir, "manifest.json")
        with open(path, encoding="utf-8") as f:
            good = f.read()
        with open(manifest_path, encoding="utf-8") as f:
            manifest = f.read()

        def rewrite(text, relock):
            os.chmod(path, 0o600)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            data = json.loads(manifest)
            if relock:
                data["artifacts"]["fabric_batch.json"] = predict.mf.file_sha256(path)
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(data, f)

        with self.subTest("khác manifest"):
            rewrite(good + " ", relock=False)
            self.assert_not_exported()
        for name, change in (("trường lạ", {"pseudo_id": "ab" * 16}), ("sai thứ tự", {"refs": self.batch["refs"][::-1]})):
            with self.subTest(name):
                rewrite(json.dumps(dict(self.batch, **change)), relock=True)
                self.assert_not_exported()
        rewrite(good, relock=True)
        with self.subTest("nguồn dữ liệu không phải giả lập"), open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(dict(json.loads(manifest), data_origin="REAL_ELECTION"), f)
            f.flush()
            self.assert_not_exported()
        rewrite(good, relock=True)
        extra = os.path.join(self.run_dir, "extra.csv")
        with self.subTest("file chưa phân loại"), open(extra, "w", encoding="utf-8"):
            self.assert_not_exported()
        os.unlink(extra)
        out = self.export()
        with self.subTest("đích đã có"), self.assertRaises(FileExistsError):
            privacy.export_shareable(self.run_dir, out)
        with self.subTest("đích trong git"), self.assertRaises(privacy.sec.SecretPathError):
            privacy.export_shareable(self.run_dir, os.path.join(os.path.dirname(os.path.abspath(__file__)), "export"))


    def put_batch(self, **change):
        """Ghi lại fabric_batch.json và khóa lại trong manifest, để chỉ còn luật đang thử chặn được."""
        path = os.path.join(self.run_dir, "fabric_batch.json")
        manifest = read_json(self.run_dir, "manifest.json")
        os.chmod(path, 0o600)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(self.batch, **change), f)
        manifest["artifacts"]["fabric_batch.json"] = predict.mf.file_sha256(path)
        with open(os.path.join(self.run_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f)

    def test_bad_batch_error_repeats_nothing(self):
        def refused():
            with self.assertRaises(privacy.PrivacyPolicyError) as caught:
                self.export()
            self.assertIsNone(caught.exception.__context__)            # ValueError cũ giữ nguyên giá trị
            self.assertIsNone(caught.exception.__cause__)
            self.assertNotIn("SECRET", str(caught.exception))
            self.assert_not_exported()
        for name, change in (("tên trường lạ", {"SECRET_ten": 1}), ("count", {"count": "SECRET"}),
                             ("version", {"schema_version": "SECRET"}), ("root", {"expected_root_local_only": "SECRET"})):
            with self.subTest(name):
                self.put_batch(**change)
                refused()
        path = os.path.join(self.run_dir, "fabric_batch.json")
        manifest = read_json(self.run_dir, "manifest.json")
        for name, data in (("không phải JSON", b"SECRET"), ("không phải UTF-8", b'"\xff SECRET"')):
            with self.subTest(name):
                with open(path, "wb") as f:
                    f.write(data)
                manifest["artifacts"]["fabric_batch.json"] = predict.mf.file_sha256(path)
                with open(os.path.join(self.run_dir, "manifest.json"), "w", encoding="utf-8") as f:
                    json.dump(manifest, f)
                refused()

    def test_run_without_batch_file_is_not_exported(self):
        path = os.path.join(self.run_dir, "fabric_batch.json")
        os.chmod(path, 0o600)                       # artifact đã khóa: Windows không xóa được file chỉ đọc
        os.unlink(path)
        self.assert_not_exported()

    def test_batch_with_a_file_map_is_not_exported(self):
        for name, change in (("khóa định danh", {"name": "x"}), ("khóa là tên ảnh", {"PHIEU_RIENG_1.PNG": 1})):
            with self.subTest(name):
                self.put_batch(**change)
                with self.assertRaises(privacy.UnlinkabilityViolationError) as caught:
                    self.export()
                self.assertNotIn("PHIEU_RIENG", str(caught.exception))
                self.assert_not_exported(privacy.UnlinkabilityViolationError)

    def test_batch_and_set_ids_are_plain_tokens(self):
        for field in ("batch_id", "set_id"):
            for value in ("a/b", "a\\b", "a b", "a.b", "PHIEU_RIENG.png", "a\n", "lô", "a" * 129):
                with self.subTest(field, value=value):
                    self.put_batch(**{field: value})
                    with self.assertRaises(privacy.PrivacyPolicyError) as caught:
                        self.export()
                    self.assertNotIn(value, str(caught.exception))
                    self.assert_not_exported()
        self.put_batch(batch_id="a" * 128, set_id="A_z-0")
        self.assertTrue(os.path.isdir(self.export()))


class TestInventory(FakeRunCase):
    def test_t_priv_01_t_priv_09_t_xa_14_every_file_is_classified(self):
        system_tmp = os.path.join(self.dir, "system_tmp")
        os.mkdir(system_tmp)
        shm = set(os.listdir("/dev/shm")) if os.path.isdir("/dev/shm") else set()
        with mock.patch.object(tempfile, "tempdir", system_tmp):
            self.load_dataset.side_effect = self.write_processed
            self.run_main()
            csv_dir = os.path.join(self.dir, "csv")
            os.mkdir(csv_dir)
            PredictCase.run_cli(self, os.path.join(self.dir, "src", "0.png"), "--csv", os.path.join(csv_dir, "out.csv"), "--annotate")
            out = self.export()
        with mock.patch.dict(os.environ, self.env):
            opstore.OpeningStore(self.run_dir, self.secrets).verify(
                self.commits, reason_code="SYNTHETIC_AUDIT_VERIFICATION", case_ref="CASE-" + "0" * 32,
                verifiers=["OP-00000001", "OP-00000002"])
        self.assertEqual(os.listdir(system_tmp), [])
        if os.path.isdir("/dev/shm"):
            self.assertEqual(set(os.listdir("/dev/shm")) - shm, set())
        runs = os.path.join(self.results, "runs")
        self.assertEqual(os.listdir(runs), [self.run_id])
        places = {"run": self.run_dir, "results": self.results, "secrets": self.secrets, "csv": csv_dir, "export": out,
                  "processed": os.path.dirname(self.cfg["data"]["processed_npz"])}
        inventory = {}
        for place, top in places.items():
            for path in tree(top)[1]:
                if place != "results" or not path.startswith(runs + os.sep):
                    name = os.path.relpath(path, top).replace(os.sep, "/")
                    inventory[f"{place}/{name}"] = privacy.classify(place, name)
        self.assertEqual({n for n, c in inventory.items() if c == privacy.SHAREABLE},
                         {"run/fabric_batch.json", "export/fabric_batch.json", "export/export_manifest.json"})
        annotated = {c for n, c in inventory.items() if n.startswith("results/annotated/")}
        self.assertEqual(annotated, {privacy.LOCAL_SECRET})            # PD-05 (a)
        for place, patterns in privacy.ARTIFACT_CLASSES.items():       # không có dòng thừa trong bảng phân loại
            for pattern in patterns:
                self.assertTrue([n for n in inventory if n.startswith(place + "/") and privacy.fnmatch.fnmatchcase(
                    n[len(place) + 1:], pattern)], (place, pattern))

    def test_unknown_files_are_refused(self):
        for place, name in (("run", "notes.txt"), ("run", "models/a/b.pt"), ("results", "runs2/x"), ("csv", "a.xlsx")):
            with self.subTest(name), self.assertRaises(privacy.PrivacyPolicyError):
                privacy.classify(place, name)


class TestPredictPrivacy(PredictCase):
    def test_t_sec_04_t_priv_05_no_source_name_in_csv_console_or_image_names(self):
        printed = self.run_cli(self.raw, "--csv", self.csv, "--annotate", "--synthetic-debug-console")
        rows = read_rows(self.csv)
        images = sorted(os.listdir(self.annotated))
        self.assertEqual((len(rows), len(images)), (40, 40))
        self.assertEqual(sorted(r["annotated"] for r in rows), images)
        self.assertNotIn("file", rows[0])
        for name in images:
            self.assertRegex(name, r"\A[0-9a-f]{16}\.png\Z")            # pseudo_id dài 32 ký tự
        with open(self.csv, encoding="utf-8") as f:
            text = f.read()
        for name in os.listdir(self.raw):
            self.assertNotIn(name, [r["annotated"] for r in rows])
        self.assertNotIn(self.raw, text + printed)
        self.assertEqual({r["evaluation_label"] for r in rows}, {privacy.EVALUATION_LABEL})
        self.assertIn(privacy.EVALUATION_LABEL, printed)

    def test_t_xa_13_marked_boxes_are_not_printed(self):
        """Ô được đánh dấu là nội dung phiếu: chỉ nằm trong CSV và ảnh đánh dấu (LOCAL_SECRET), không ra màn hình."""
        printed = self.run_cli(os.path.join(self.raw, "0.png"), "--csv", self.csv, "--synthetic-debug-console")
        self.assertIn("Phát hiện dấu trong 1 ô.", printed)
        for leak in ("đại biểu", "[0]", "0.9"):
            self.assertNotIn(leak, printed)
        self.assertEqual([r["marked_boxes"] for r in read_rows(self.csv)], ["[0]"])
        with mock.patch("builtins.input", side_effect=[os.path.join(self.raw, "0.png"), ""]):
            self.assertNotIn("đại biểu", self.run_cli("--synthetic-debug-console"))
        for label in main.CFG["labels"]:
            self.assertNotIn("đại biểu", predict.explain(label, [0, 1, 2, 3], 1.0, 1.0))

    def console(self, marks, label, *argv, typed=()):
        """Mọi chữ predict.main() in ra (stdout và stderr), bỏ tên ngẫu nhiên của ảnh đánh dấu."""
        c45 = mock.Mock(leaf_size=lambda H: np.array([100]), predict_proba=lambda H: np.eye(5)[[label]])
        th = {"tau_cnn": 0.0, "tau_c45": 0.0, "leaf_min_n": 0, **ANY_QUALITY}
        out = io.StringIO()
        with mock.patch.dict(predict.CFG, {"results_dir": self.results}), \
                mock.patch.multiple(predict, load_models=lambda: (c45, (None, None), th),
                                    predict_marks_ensemble=lambda *a: three([marks]),
                                    rule_flags=lambda *a: (False, False)), \
                mock.patch("sys.argv", ["predict.py", *argv]), mock.patch("builtins.input", side_effect=[*typed, ""]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            predict.main()
        return re.sub(r"[0-9a-f]{16}\.png", "ANH", out.getvalue())

    def test_t_xa_13_console_is_the_same_for_other_boxes(self):
        image = os.path.join(self.raw, "0.png")
        for name, argv, typed in (("file", [image, "--synthetic-debug-console"], ()), ("folder", [self.raw, "--synthetic-debug-console"], ()),
                                  ("annotate", [image, "--annotate", "--synthetic-debug-console"], ()), ("interactive", ["--synthetic-debug-console"], (image,))):
            for label in range(5):
                for left, right in (([.91, .02, .83, .04, .05], [.02, .91, .04, .83, .05]),
                                    ([.91, .82, .83, .84, .05], [.05, .82, .83, .84, .91])):
                    with self.subTest(name, label=label):
                        self.assertEqual(self.console(left, label, *argv, typed=typed),
                                         self.console(right, label, *argv, typed=typed))

    # WP-Q: không có --layout thì có thêm một dòng cố định, giống nhau cho mọi nhãn.
    DEFAULT_BOXES = ("CẢNH BÁO: dùng ô mặc định (không có --layout, hoặc --layout thiếu mục). Ảnh sinh ra bị xoay "
                     "tới 3 độ nên ô có thể lệch: dùng --layout boxes.json.\n")

    def quiet(self, processed, unreadable=0, names=0, interactive=False):
        """Toàn bộ màn hình khi không có cờ: chỉ số ảnh và các trạng thái cố định."""
        hint = "  Gợi ý                : ảnh phải là file ảnh đọc được và đúng cỡ được hỗ trợ\n" if unreadable else ""
        source = "" if interactive else "file --csv, hoặc "
        return (f"\n  Số ảnh đã xử lý      : {processed}\n  Số ảnh không đọc được: {unreadable}\n" + hint
                + "  Ảnh đánh dấu         : ANH\n" * names
                + "  Nghiệp vụ            : PENDING_REVIEW  |  pháp lý: LEGAL_UNRESOLVED\n"
                + f"  Phạm vi              : {privacy.EVALUATION_LABEL}\n"
                + f"  Chi tiết             : {source}chạy lại với --synthetic-debug-console\n")

    def test_console_without_flag_is_the_same_for_every_label_and_mark_count(self):
        image = os.path.join(self.raw, "0.png")
        prompt = "Nhập đường dẫn ảnh (hoặc kéo-thả file vào đây), Enter để kiểm tra; để trống để thoát.\n"
        boxes = self.DEFAULT_BOXES
        cases = (("file", [image], (), boxes + self.quiet(1)), ("folder", [self.raw], (), boxes + self.quiet(40)),
                 ("annotate", [image, "--annotate"], (), boxes + self.quiet(1, names=1)),
                 ("interactive", [], (image, image), prompt + boxes + self.quiet(1, interactive=True) * 2))
        for label in range(5):
            for n in (0, 1, 3, 5):
                for name, argv, typed, expected in cases:
                    with self.subTest(name, label=label, marks=n):
                        self.assertEqual(self.console([.99] * n + [.01] * (5 - n), label, *argv, typed=typed), expected)

    def test_console_without_flag_counts_unreadable_images(self):
        bad = os.path.join(self.raw, "bad.png")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("x")
        self.assertEqual(self.console([.99, 0, 0, 0, 0], 0, self.raw), self.DEFAULT_BOXES + self.quiet(41, unreadable=1))
        self.assertEqual(self.console([.99, 0, 0, 0, 0], 0, bad), self.DEFAULT_BOXES + self.quiet(1, unreadable=1))

    def test_csv_without_an_input_is_refused_before_loading(self):
        with mock.patch("builtins.input", return_value=""), self.assertRaises(SystemExit) as caught:
            self.run_cli("--csv", self.csv)
        self.assertIn("--csv", caught.exception.code)
        self.load_models.assert_not_called()
        self.assertFalse(os.path.exists(self.csv))

    def test_abbreviated_options_are_refused(self):
        for option in ("--synth", "--s", "--annot"):
            err = io.StringIO()
            with self.subTest(option), contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as caught:
                self.run_cli(os.path.join(self.raw, "0.png"), option)
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(option, err.getvalue())

    def test_debug_console_needs_the_synthetic_origin(self):
        for origin in (None, "REAL_ELECTION", "synthetic_research_only", "SYNTHETIC_RESEARCH_ONLY "):
            with self.subTest(origin=origin), self.assertRaises(SystemExit) as caught:
                self.run_cli(self.raw, "--synthetic-debug-console", origin=origin)
            self.assertIsInstance(caught.exception.code, str)
            self.load_models.assert_not_called()

    def test_folder_is_processed_in_random_order(self):
        """Nếu không, thời điểm tạo ảnh đánh dấu và thứ tự dòng CSV đều lộ thứ tự tên file."""
        orders = []
        for _ in range(2):
            with mock.patch.object(predict, "predict_one", return_value={"error": "x"}) as one:
                self.run_cli(self.raw, "--synthetic-debug-console")
            orders.append([c.args[0] for c in one.call_args_list])
            with mock.patch.object(predict, "predict_one", side_effect=[{"error": str(i)} for i in range(40)]):
                shown = [line.split()[-1] for line in self.run_cli(self.raw, "--synthetic-debug-console").splitlines() if "LỖI" in line]
            self.assertEqual(sorted(shown, key=int), [str(i) for i in range(40)])
            self.assertNotEqual(shown, sorted(shown, key=int))         # thứ tự in khác cả thứ tự đọc file
        self.assertEqual(sorted(orders[0]), sorted(orders[1]))
        self.assertNotEqual(orders[0], sorted(orders[0]))
        self.assertNotEqual(orders[0], orders[1])

    def test_unreadable_image_is_not_named(self):
        bad = os.path.join(self.raw, "TEN_RIENG.png")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("x")
        broken = os.path.join(self.raw, "TEN_RIENG_2.png")
        images = [bad]
        if SYMLINKS:
            os.symlink(os.path.join(self.dir, "TEN_RIENG_3.png"), broken)
            images.append(broken)
        with tempfile.TemporaryFile() as err:                         # OpenCV in thẳng ra fd 2
            saved = os.dup(2)
            os.dup2(err.fileno(), 2)
            try:
                printed = "".join(self.run_cli(image, "--synthetic-debug-console") for image in images)
            finally:
                os.dup2(saved, 2)
                os.close(saved)
            err.seek(0)
            self.assertNotIn("TEN_RIENG", printed + err.read().decode())
        self.assertEqual(printed.count("LỖI: không đọc được ảnh"), len(images))

    def test_t_priv_07_no_option_creates_a_file_map(self):
        out = io.StringIO()
        with mock.patch("sys.argv", ["predict.py", "-h"]), contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            predict.main()
        self.assertEqual(set(re.findall(r"--[a-z][a-z-]*", out.getvalue())),
                         {"--help", "--layout", "--csv", "--annotate", "--synthetic-debug-console"})

    def test_undeclared_or_real_data_refused(self):
        for origin in (None, "REAL_ELECTION"):
            with self.subTest(origin), self.assertRaises(SystemExit):
                self.run_cli(self.raw, "--csv", self.csv, origin=origin)
            self.load_models.assert_not_called()
            self.assertFalse(os.path.exists(self.csv))

    def test_t_xa_15_no_annotated_image_unless_requested(self):
        for target in (os.path.join(self.raw, "0.png"), self.raw):
            printed = self.run_cli(target)
            self.assertFalse(os.path.exists(self.annotated))
            self.assertNotIn("Ảnh đánh dấu", printed)


if __name__ == "__main__":
    unittest.main()
