#!/usr/bin/env python3
"""Bounded decision allocation, merge, reference and runtime compatibility checks."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from uuid import UUID

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = load("guard", "hooks/guard-state-ids.py")
coverage = load("coverage", "templates/state/check-requirement-coverage.py")


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / "project"
        shutil.copytree(ROOT / "test/fixtures/toy-project", self.project)
        self.file = self.project / "docs/furca/decisions.md"
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                        GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")

    def run_cmd(self, args, ok=0, env=None, payload=None):
        p = subprocess.run(args, cwd=self.project, env=env or self.env, text=True,
                           input=json.dumps(payload) if payload else None, capture_output=True)
        self.assertEqual(p.returncode, ok, p.stdout + p.stderr)
        return p.stdout

    def generate(self, path=None):
        value = self.run_cmd([sys.executable, str(path or ROOT / "templates/state/new-decision-id.py")]).strip()
        self.assertRegex(value, r"^D-[0-9a-f]{32}$")
        self.assertEqual(UUID(hex=value[2:]).version, 4)
        return value

    def checks(self, ok=0, validator=None):
        result = self.run_cmd(["bash", str(ROOT / "templates/state/check-ids.sh")], ok)
        result += self.run_cmd(["bash", str(validator or ROOT / "test/state-format.test.sh"), str(self.project)], ok)
        return result

    def branch_merge(self, collide=False):
        self.run_cmd(["git", "init", "-q", "-b", "base"])
        self.run_cmd(["git", "add", "."])
        self.run_cmd(["git", "commit", "-qm", "Base fixture"])
        self.run_cmd(["git", "checkout", "-qb", "first"])
        first = self.generate()
        self.file.write_text(f"## {first}: First decision\n\n" + self.file.read_text())
        self.run_cmd(["git", "commit", "-qam", "First decision"])
        self.run_cmd(["git", "checkout", "-qb", "second", "base"])
        second = first if collide else self.generate()
        if not collide:
            self.assertNotEqual(first, second)
        with self.file.open("a") as stream:
            stream.write(f"\n| {second} | 2026-12-23 | Different decision | why | auto |\n")
        self.run_cmd(["git", "commit", "-qam", "Second decision"])
        self.run_cmd(["git", "merge", "--no-edit", "first"])
        return first, second

    def test_independent_branches_and_references(self):
        first, second = self.branch_merge()
        progress = self.project / "progress.md"
        progress.write_text(progress.read_text() + f"\n2026-12-23 00:00 [setup] {first}, {second}, D001\n")
        questions = self.project / "docs/furca/questions.md"
        questions.write_text(questions.read_text() + f"\n| Q099 | question | — | auto | → {second} |\n")
        self.checks()
        for did in ("D001", first, second):
            coverage.local_file(self.project.resolve(), "docs/furca/decisions.md#" + did)
        missing = self.generate()
        with self.assertRaises(ValueError):
            coverage.local_file(self.project.resolve(), "docs/furca/decisions.md#" + missing)
        progress.write_text(progress.read_text() + f"2026-12-23 00:00 [setup] {missing}\n")
        self.run_cmd(["bash", str(ROOT / "test/state-format.test.sh"), str(self.project)], 1)

    def test_clean_git_merge_with_collision_is_rejected(self):
        did, _ = self.branch_merge(collide=True)
        self.assertIn(did, self.checks(ok=1))

    def test_write_guard_formats_and_legacy(self):
        did = self.generate()
        text = f"## {did}: First\n| {did} | date | Different | why | auto |\n"
        self.assertEqual(guard.self_duplicates({"content": text}), [did])
        self.assertEqual(guard.declared_ids("## D1000: Legacy\n## D001suffix invalid\n"), ["D1000"])
        self.assertEqual(guard.declared_ids(f"<!--\n{text}-->"), [])
        self.assertEqual(guard.added_ids({"old_string": f"## {did}: First", "new_string": f"## {did}: Updated"}), [])
        self.file.write_text(text)
        out = self.run_cmd([sys.executable, str(ROOT / "hooks/guard-state-ids.py")], payload={
            "tool_name": "Write", "tool_input": {"file_path": str(self.file), "content": text}})
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        out = self.run_cmd([sys.executable, str(ROOT / "hooks/guard-state-ids.py")], payload={
            "tool_name": "Edit", "tool_input": {"file_path": str(self.file), "old_string": "", "new_string": f"## {did}: Third"}})
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.file.write_text("## D1000: Legacy\n| D1000 | date | Other | why | auto |\n")
        self.assertIn("D1000", self.checks(ok=1))

    def test_installed_codex_generator_validator_and_patch(self):
        home = Path(self.tmp.name) / "codex"
        env = dict(self.env, CODEX_HOME=str(home))
        self.run_cmd([sys.executable, str(ROOT / "adapters/codex/install.py")], env=env)
        bundle = home / "furca/runtime"
        did = self.generate(bundle / "templates/state/new-decision-id.py")
        with self.file.open("a") as stream:
            stream.write(f"\n## {did}: New decision\n")
        self.checks(validator=bundle / "test/state-format.test.sh")
        patch = f"*** Begin Patch\n*** Update File: {self.file}\n@@\n+## {did}: Duplicate\n*** End Patch"
        out = self.run_cmd([sys.executable, str(ROOT / "adapters/codex/hook.py")], env=env, payload={
            "hook_event_name": "PreToolUse", "tool_name": "apply_patch", "cwd": str(self.project),
            "tool_input": {"input": patch}})
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.run_cmd([sys.executable, str(ROOT / "adapters/codex/install.py"), "--check"], env=env)


if __name__ == "__main__":
    unittest.main()
