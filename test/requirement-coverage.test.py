#!/usr/bin/env python3
"""Exercise real package links and acceptance failures in isolated projects."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "templates/state/check-requirement-coverage.py"
module = importlib.util.spec_from_file_location("coverage_check", HELPER)
checker = importlib.util.module_from_spec(module)
module.loader.exec_module(checker)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.write("tasks.md", "| T001 | api | — | done | create | — | 1 |\n| T002 | api | — | todo | retry | — | 2 |\n")
        self.write("docs/furca/decisions.md", "# Decisions\n\n| D001 | today | Reject invalid URLs | safety | owner |\n")
        self.write("evidence/run.md", "Revision: test revision\nValid URL created one record; invalid URL created none.\n")
        self.spec = checker.START + "\n| id | sources | criterion | block | tasks | verification |\n| --- | --- | --- | --- | --- | --- |\n| AC001 | docs/furca/decisions.md#D001 | Reject invalid URLs | api | T001 | Submit valid and invalid URLs; inspect saved records |\n" + checker.END
        self.block = checker.EVIDENCE_START + "\n| id | result | evidence |\n| --- | --- | --- |\n| AC001 | pass | evidence/run.md |\n" + checker.EVIDENCE_END
        self.write("docs/furca/spec.md", self.spec)
        self.write("docs/furca/blocks/api.md", self.block)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_plan_and_acceptance_cli(self):
        for args in ([], ["--accept", "--block", "api"]):
            proc = subprocess.run([sys.executable, str(HELPER), str(self.root), *args], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("PASS:", proc.stdout)

    def test_legacy_is_explicitly_skipped(self):
        self.write("docs/furca/spec.md", "# Existing spec")
        self.assertIn("SKIP: legacy", checker.check(self.root))

    def test_broken_plan_links_fail(self):
        for old, new in [("#D001", "#D099"), ("T001 | Submit", "T099 | Submit"),
                         ("| api | T001", "| unknown | T001"),
                         ("| Reject invalid URLs |", "| — |"),
                         ("docs/furca/decisions.md#D001", "missing.md"),
                         ("docs/furca/decisions.md#D001", "../outside.md")]:
            with self.subTest(new=new):
                self.write("docs/furca/spec.md", self.spec.replace(old, new))
                with self.assertRaises(ValueError): checker.check(self.root)

    def test_task_must_belong_to_block(self):
        self.write("tasks.md", "| T001 | web | — | done | create | — | 1 |\n")
        with self.assertRaisesRegex(ValueError, "does not belong"): checker.check(self.root)

    def test_empty_malformed_duplicate_map_fails(self):
        row = self.spec.splitlines()[3]
        variants = [self.spec.replace(row, ""), self.spec.replace(row, row + "\n" + row),
                    self.spec.replace(checker.END, ""), self.spec.replace("| api | T001", "| api | | T001")]
        for text in variants:
            with self.subTest(text=text):
                self.write("docs/furca/spec.md", text)
                with self.assertRaises(ValueError): checker.check(self.root)

    def test_absent_failed_or_empty_evidence_fails(self):
        for text in ("# Block", self.block.replace("| pass |", "| unverified |"),
                     self.block.replace("evidence/run.md", "missing.md")):
            with self.subTest(text=text):
                self.write("docs/furca/blocks/api.md", text)
                with self.assertRaises(ValueError): checker.check(self.root, accept=True)
        self.write("docs/furca/blocks/api.md", self.block)
        self.write("evidence/run.md", "\n")
        with self.assertRaises(ValueError): checker.check(self.root, accept=True)

    def test_future_stage_does_not_block_current_acceptance(self):
        extra = "| AC002 | docs/furca/decisions.md#D001 | Retry safely | api | T002 | Retry and inspect one record |\n"
        self.write("docs/furca/spec.md", self.spec.replace(checker.END, extra + checker.END))
        self.assertIn("PASS", checker.check(self.root, accept=True, block="api", tasks="T001"))
        with self.assertRaisesRegex(ValueError, "AC002"): checker.check(self.root, accept=True)
        with self.assertRaises(ValueError): checker.check(self.root, accept=True, block="unknown")

    def test_package_gate_and_installed_codex_command(self):
        project = self.root / "prepared project"
        shutil.copytree(ROOT / "test/fixtures/toy-project", project)
        spec = project / "docs/furca/spec.md"
        spec.write_text(spec.read_text() + "\n" + self.spec)
        command = ["bash", str(ROOT / "test/package.test.sh"), str(project)]
        valid = subprocess.run(command, text=True, capture_output=True)
        self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
        spec.write_text(spec.read_text().replace("| api | T001 | Submit", "| api | T999 | Submit"))
        broken = subprocess.run(command, text=True, capture_output=True)
        self.assertNotEqual(broken.returncode, 0)
        self.assertIn("T999", broken.stderr)
        home, codex = self.root / "home", self.root / "codex"
        env = dict(os.environ, HOME=str(home), CODEX_HOME=str(codex))
        installed = subprocess.run(["bash", str(ROOT / "install.sh"), "--runtime", "codex"], env=env, text=True, capture_output=True)
        self.assertEqual(installed.returncode, 0, installed.stderr)
        ref = codex / "skills/ordo/references/requirements.md"
        self.assertTrue(ref.is_file())
        helper = codex / "furca/runtime/templates/state/check-requirement-coverage.py"
        valid = subprocess.run([sys.executable, str(helper), str(self.root), "--accept"], text=True, capture_output=True)
        self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
        self.write("docs/furca/blocks/api.md", self.block.replace("| pass |", "| fail |"))
        broken = subprocess.run([sys.executable, str(helper), str(self.root), "--accept"], text=True, capture_output=True)
        self.assertNotEqual(broken.returncode, 0)
        self.assertIn("AC001", broken.stderr)


if __name__ == "__main__":
    unittest.main()
