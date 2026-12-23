#!/usr/bin/env python3
"""Focused acceptance against two synthetic direct importers, including tests."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get("FURCA_TEST_ROOT", Path(__file__).resolve().parents[1]))
HELPER = ROOT / "templates/state/check-requirement-coverage.py"
spec = importlib.util.spec_from_file_location("coverage", HELPER)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class Consumers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name, body in {"api.py": "def value(): return 7\n",
                           "production.py": "from api import value\nassert value() == 7\n",
                           "test_api.py": "from api import value\nassert value() == 7\n"}.items():
            (self.root / name).write_text(body)
        # Discovery is performed explicitly here, never by replaying manifest data.
        search = subprocess.run(["rg", "-l", "from api import", "--glob", "*.py", "."], cwd=self.root, capture_output=True, text=True, check=True)
        (self.root / "search.txt").write_text(search.stdout)
        self.assertEqual(set(search.stdout.splitlines()), {"./production.py", "./test_api.py"})
        receipts = []
        consumers = []
        for name, kind in [("production.py", "production"), ("test_api.py", "test")]:
            result = subprocess.run([sys.executable, name], cwd=self.root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            (self.root / (name + ".log")).write_text(f"Executed {name}: exit {result.returncode}; assertion passed\n")
            receipts.append(dict(id=name, status="pass", executed=True, exit_code=0, checks=1,
                                 revision="fixture", command=f"python3 {name}", consumers=[name], evidence=name + ".log"))
            consumers.append(dict(path=name, kind=kind, resolution=dict(status="checked", receipts=[name])))
        self.data = dict(version=1, revision="fixture", apis=[dict(entry="api.py", search=dict(command="rg -l 'from api import' --glob '*.py' .", evidence="search.txt"), consumers=consumers)], receipts=receipts)

    def check(self, data=None):
        (self.root / "consumers.json").write_text(json.dumps(data or self.data))
        return checker.consumer_check(self.root, "consumers.json")

    def test_both_importers_have_executed_checks(self):
        self.assertIn("PASS:", self.check())

    def test_omitted_test_consumer_refused_before_general_gate(self):
        del self.data["apis"][0]["consumers"][1]["resolution"]
        self.data["receipts"].pop()
        self.check_file()
        result = subprocess.run([sys.executable, str(HELPER), str(self.root), "--accept", "--consumers", "consumers.json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("test_api.py: run a narrow targeted check", result.stderr)
        self.assertNotIn("spec.md", result.stderr)

    def check_file(self):
        (self.root / "consumers.json").write_text(json.dumps(self.data))

    def test_non_applicable_requires_concrete_basis(self):
        consumer = self.data["apis"][0]["consumers"][1]
        consumer["resolution"] = dict(status="non-applicable", basis="unchanged-contract", reason="This importer uses value() without arguments; only the optional keyword contract changed.", evidence="test_api.py")
        self.assertIn("PASS:", self.check())
        for reason in ("", "TODO", "environment-unconfirmed", "не запускалось"):
            consumer["resolution"]["reason"] = reason
            with self.assertRaises(ValueError): self.check()

    def test_unexecuted_failed_empty_stale_receipts_cannot_hide_behind_reason(self):
        for field, value in [("status", "environment-unconfirmed"), ("executed", False), ("checks", 0), ("exit_code", 1), ("revision", "old"), ("consumers", ["production.py"])]:
            data = copy.deepcopy(self.data)
            data["receipts"][1][field] = value
            data["receipts"][1]["reason"] = "Approved check"
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "test_api.py: receipt"):
                self.check(data)

    def test_search_and_receipt_commands_are_only_data(self):
        self.data["apis"][0]["search"]["command"] = "touch MUST_NOT_EXIST"
        self.data["receipts"][0]["command"] = "touch MUST_NOT_EXIST"
        self.check()
        self.assertFalse((self.root / "MUST_NOT_EXIST").exists())
        self.data["receipts"][0]["evidence"] = "../outside"
        with self.assertRaises(ValueError): self.check()

    def test_legacy_requirement_acceptance_unchanged(self):
        (self.root / "docs/furca").mkdir(parents=True)
        (self.root / "docs/furca/spec.md").write_text("# Legacy")
        self.assertIn("SKIP: legacy", checker.check(self.root, accept=True))


if __name__ == "__main__":
    unittest.main()
