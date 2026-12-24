#!/usr/bin/env python3
"""Focused acceptance against importers and non-importing text-target tests."""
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


class TextMutator(unittest.TestCase):
    def test_refactored_anchor_requires_real_narrow_mutator_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "tests").mkdir()
            target = root / "src/shared.py"
            target.write_text("def value(): return 7  # OLD_GUARD\n")
            importer = "from src.shared import value\nassert value() == 7\nprint('import assertion passed')\n"
            (root / "ordinary.py").write_text(importer)
            # This external test reads and patches text; it never imports shared.
            mutator = root / "tests/mutation_guard.py"
            mutator.write_text(
                "from pathlib import Path\n"
                "text = Path('src/shared.py').read_text()\n"
                "anchor = 'return 7  # OLD_GUARD'\n"
                "assert text.count(anchor) == 1, 'stale mutation anchor'\n"
                "patched = text.replace(anchor, 'return 8  # MUTATED')\n"
                "namespace = {}\nexec(patched, namespace)\n"
                "assert namespace['value']() == 8\n"
                "print('one harmless in-memory mutation checked')\n")
            (root / "tests/mutation_unrelated.py").write_text(
                "raise AssertionError('unrelated mutation must not run')\n")

            def run(path):
                return subprocess.run([sys.executable, path], cwd=root, capture_output=True, text=True)

            old = run("tests/mutation_guard.py")
            self.assertEqual(old.returncode, 0, old.stderr)
            # Same public API; only the text anchor changes.
            target.write_text("def value(): return 7  # NEW_GUARD\n")
            stale = run("tests/mutation_guard.py")
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("stale mutation anchor", stale.stderr)
            imported = run("ordinary.py")
            self.assertEqual(imported.returncode, 0, imported.stderr)
            search_args = ["rg", "-n", "-F", "-e", "src/shared.py", "-e", "shared.py",
                           "-e", "OLD_GUARD", "-e", "NEW_GUARD", "tests"]
            search = subprocess.run(search_args, cwd=root, capture_output=True, text=True, check=True)
            self.assertIn("tests/mutation_guard.py:", search.stdout)
            self.assertNotIn("mutation_unrelated.py", search.stdout)
            self.assertNotIn("import shared", mutator.read_text())
            self.assertNotIn("from src.shared", mutator.read_text())
            imports = subprocess.run(["rg", "-l", "-F", "from src.shared import", "--glob", "*.py", "."],
                                     cwd=root, capture_output=True, text=True, check=True)
            self.assertEqual(imports.stdout.splitlines(), ["./ordinary.py"])
            (root / "search.txt").write_text(
                "Scope: tests; literal source path/basename and old/new diff anchors.\n" + search.stdout +
                "Reviewed: mutation_guard.py reads/patches shared text; unrelated file has no target.\n"
                "Import search: rg -l -F 'from src.shared import' --glob '*.py' .\n" + imports.stdout +
                "No dynamic completeness claim.\n")
            (root / "ordinary.log").write_text(imported.stdout + imported.stderr)
            (root / "stale.log").write_text(stale.stdout + stale.stderr)
            data = dict(version=1, revision="refactored", apis=[dict(entry="src/shared.py",
                        search=dict(command=" ".join(search_args), evidence="search.txt"), consumers=[
                            dict(path="ordinary.py", kind="production", resolution=dict(status="checked", receipts=["ordinary"])),
                            dict(path="tests/mutation_guard.py", kind="test")])], receipts=[
                        dict(id="ordinary", status="pass", executed=True, exit_code=0, checks=1,
                             revision="refactored", command="python3 ordinary.py", consumers=["ordinary.py"], evidence="ordinary.log")])

            def accept():
                (root / "consumers.json").write_text(json.dumps(data))
                return subprocess.run([sys.executable, str(HELPER), str(root), "--accept",
                                       "--consumers", "consumers.json"], capture_output=True, text=True)

            def refused():
                result = accept()
                self.assertEqual(result.returncode, 1)
                self.assertIn("tests/mutation_guard.py:", result.stderr)
                self.assertNotIn("spec.md", result.stderr)  # refused before the general/stand gate

            refused()  # missing resolution
            consumer = data["apis"][0]["consumers"][1]
            consumer["resolution"] = dict(status="checked", receipts=["mutator"])
            refused()  # missing receipt
            good = dict(id="mutator", status="pass", executed=True, exit_code=0, checks=1,
                        revision="refactored", command="python3 tests/mutation_guard.py",
                        consumers=["tests/mutation_guard.py"], evidence="stale.log")
            for changes in [dict(status="failed", exit_code=stale.returncode), dict(executed=False),
                            dict(status="not-executed"), dict(status="environment-unconfirmed"),
                            dict(revision="before-refactor")]:
                with self.subTest(changes=changes):
                    data["receipts"] = [data["receipts"][0], dict(good, **changes)]
                    refused()

            mutator.write_text(mutator.read_text().replace("OLD_GUARD", "NEW_GUARD"))
            fixed = run("tests/mutation_guard.py")
            self.assertEqual(fixed.returncode, 0, fixed.stderr)
            self.assertIn("one harmless", fixed.stdout)
            self.assertEqual(target.read_text(), "def value(): return 7  # NEW_GUARD\n")
            (root / "fixed.log").write_text(fixed.stdout + fixed.stderr)
            data["receipts"] = [data["receipts"][0], dict(good, evidence="fixed.log")]
            self.assertIn("PASS:", checker.consumer_check(root, self.write_manifest(root, data)))
            (root / "docs/furca").mkdir(parents=True)
            (root / "docs/furca/spec.md").write_text("# Legacy synthetic package\n")
            accepted = accept()
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertIn("PASS:", accepted.stdout)
            self.assertIn("SKIP: legacy", accepted.stdout)

    @staticmethod
    def write_manifest(root, data):
        (root / "consumers.json").write_text(json.dumps(data))
        return "consumers.json"


if __name__ == "__main__":
    unittest.main()
