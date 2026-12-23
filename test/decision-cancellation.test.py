#!/usr/bin/env python3
"""Synthetic state fixtures for cancellation, through both integrity entry points."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(os.environ.get("FURCA_TEST_ROOT", Path(__file__).resolve().parents[1]))
FIXTURE = Path(__file__).resolve().parent / "fixtures/toy-project"


class Cancellation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / "project"
        shutil.copytree(FIXTURE, self.project)
        self.decisions = self.project / "docs/furca/decisions.md"
        self.tasks = self.project / "tasks.md"
        self.original = self.decisions.read_bytes()

    def cancel(self, target, by):
        if target != "D001":
            self.decisions.write_text(self.decisions.read_text() + f"\n| {target} | 2026-07-29 | Pause | Scope | owner |\n")
        self.before = self.decisions.read_bytes()
        self.decisions.write_text(self.decisions.read_text() + f"\n| {by} | 2026-07-30 | Resume [cancels:{target}] | Pause no longer needed | owner |\n")

    def task(self, text, status="todo"):
        rows = self.tasks.read_text().splitlines()
        rows = [r for r in rows if not r.startswith("| T007 |")]
        rows.append(f"| T007 | chores | — | {status} | {text} | — | 3 |")
        self.tasks.write_text("\n".join(rows) + "\n")

    def check(self, expected=None):
        for cmd in (["bash", str(ROOT / "test/state-format.test.sh"), str(self.project)],
                    ["bash", str(ROOT / "templates/state/check-ids.sh")]):
            result = subprocess.run(cmd, cwd=self.project, capture_output=True, text=True)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode == 0, expected is None, output)
            if expected:
                self.assertIn(expected, output)
        self.assertTrue(self.decisions.read_bytes().startswith(self.before))

    def pairs(self):
        return (("D001", "D-12345678123442348123456781234567"),
                ("D-11111111222243338444555555555555", "D003"))

    def test_stale_active_reference_refused(self):
        for target, by in self.pairs():
            with self.subTest(target=target):
                self.decisions.write_bytes(self.original)
                self.cancel(target, by)
                for status in ("todo", "cancelled"):
                    self.task(f"Pause under {target}", status)
                    self.check(f"T007 cites {target}, cancelled by {by}")

    def test_updated_and_removed_links_preserve_original(self):
        for target, by in self.pairs():
            with self.subTest(target=target):
                self.decisions.write_bytes(self.original)
                self.cancel(target, by)
                self.task(f"Continue under {by}")
                self.check()
                self.task("Continue without pause")
                self.check()

    def test_historical_exception_scoped_and_justified(self):
        for target, by in self.pairs():
            with self.subTest(target=target):
                self.decisions.write_bytes(self.original)
                self.cancel(target, by)
                self.task(f"[historical:{target}:Completed before cancellation; no execution constraint remains]")
                self.check()
                for reason in ("", "false", "TODO"):
                    self.task(f"[historical:{target}:{reason}]")
                    self.check(f"T007: invalid historical exception for {target}")
                self.task(f"[historical:{target}:Completed before cancellation] Still pause under {target}")
                self.check(f"T007 cites {target}, cancelled by {by}")

    def test_legacy_prose_and_invalid_cancellation(self):
        self.before = self.original
        self.task("History mentions D001; active D002")
        self.check()  # Uncancelled references remain valid.
        self.decisions.write_text(self.decisions.read_text() + "\n| D003 | 2026-07-30 | D001 cancelled in prose | Legacy note | owner |\n")
        self.check()  # No speech heuristics.
        for marker in ("[cancels:D999]", "[cancels:D003]", "[cancels:bad]"):
            self.decisions.write_bytes(self.original)
            self.decisions.write_text(self.decisions.read_text() + f"\n| D003 | 2026-07-30 | {marker} | Scope | owner |\n")
            self.check("D003:")


if __name__ == "__main__":
    unittest.main()
