import importlib.util
import os
import tempfile
import unittest

import numpy as np

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(MODULE))
NAME = "measure_stray_patterns"
_spec = importlib.util.spec_from_file_location(NAME, os.path.join(REPO, "tools", "evidence", NAME + ".py"))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


class TestReport(unittest.TestCase):
    def test_wilson_interval(self):
        np.testing.assert_allclose(tool.wilson(8, 10), (0.4902, 0.9433), atol=5e-5)
        np.testing.assert_allclose(tool.wilson(0, 10), (0.0, 0.2775), atol=5e-5)

    def test_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "out.csv")
            with open(out, "w", encoding="utf-8") as stream:
                stream.write("kept")
            with self.assertRaises(SystemExit):
                tool.main([out, tmp])
            with open(out, encoding="utf-8") as stream:
                self.assertEqual(stream.read(), "kept")

    def test_pipeline_does_not_mention_the_tool(self):
        paths = [os.path.join(MODULE, "main.py"), os.path.join(MODULE, "predict.py")]
        for root, _, files in os.walk(os.path.join(MODULE, "src")):
            paths += [os.path.join(root, f) for f in files if f.endswith(".py")]
        for path in paths:
            with open(path, encoding="utf-8") as stream:
                self.assertNotIn(NAME, stream.read(), os.path.basename(path))


if __name__ == "__main__":
    unittest.main()
