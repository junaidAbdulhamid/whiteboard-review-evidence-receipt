import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from main import receipt

ROOT = Path(__file__).resolve().parent
DEMO = json.loads((ROOT / "demo.json").read_text())


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(DEMO)

    def test_demo(self):
        got = receipt(self.data)
        self.assertEqual(got["counts"], dict(current_pass=1, current_fail=1, stale=2, missing=1))
        self.assertEqual(got["decision"], "HOLD")

    def test_ready(self):
        self.data["evidence"] = {k: dict(context=v,result="pass") for k,v in self.data["checks"].items()}
        self.assertEqual(receipt(self.data)["decision"], "READY")

    def test_changed_fields(self):
        got = {x["check"]: x for x in receipt(self.data)["checks"]}
        self.assertEqual(got["returns"]["changed"], ["base"])
        self.assertEqual(got["currency"]["changed"], ["fixture"])

    def test_multiple_drifts(self):
        self.data["evidence"]["returns"]["context"]["hunk"] = "earlier"
        got = {x["check"]: x for x in receipt(self.data)["checks"]}
        self.assertEqual(got["returns"]["changed"], ["base", "hunk"])

    def test_unknown_evidence(self):
        self.data["evidence"]["invented"] = {}
        with self.assertRaises(ValueError):
            receipt(self.data)

    def test_invalid_context(self):
        self.data["checks"]["rounding"]["fixture"] = " "
        with self.assertRaises(ValueError):
            receipt(self.data)

    def test_no_empty_pass(self):
        with self.assertRaises(ValueError):
            receipt(dict(checks={}, evidence={}))

    def test_result_validation(self):
        self.data["evidence"]["returns"]["result"] = "PASS"
        with self.assertRaises(ValueError):
            receipt(self.data)

    def test_null_evidence_is_invalid(self):
        self.data["evidence"]["returns"] = None
        with self.assertRaises(ValueError):
            receipt(self.data)

    def test_cli_hold(self):
        p = subprocess.run([sys.executable, str(ROOT / "main.py"), str(ROOT / "demo.json")],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout), receipt(self.data))

    def test_cli_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text('{"checks": {}, "checks": {}, "evidence": {}}')
            p = subprocess.run([sys.executable, str(ROOT / "main.py"), str(path)],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn("duplicate JSON key", p.stderr)
            self.assertEqual(p.stdout, "")
