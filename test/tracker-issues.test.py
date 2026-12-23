#!/usr/bin/env python3
"""Exercise the read-only issue gate with an isolated gh response adapter."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.tasks = self.work / "tasks.md"
        self.tasks.write_text(
            '| id | block | depends on | status | task | issue | stage |\n'
            '|---|---|---|---|---|---|---|\n'
            '| T001 | api | — | done | `a | b` and a\\|b | #15 | 1 |\n'
            '| T002 | api | T001 | todo | Own task | example/project#16 | 1 |\n')
        (self.work / ".furca").mkdir()
        (self.work / ".furca/tracker.json").write_text(json.dumps(dict(
            repository="example/project", tracker="example/project", project_label=None)))
        gh = self.work / "gh"
        gh.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
if sys.argv[1:3] == ["repo", "view"]:
    print('{"visibility":"PRIVATE"}')
    sys.exit(0)
assert sys.argv[1] == "api" and "--paginate" in sys.argv
assert sys.argv[-1] == "repos/example/project/issues?state=all&per_page=100"
pathlib.Path(os.environ["GH_CALL"]).write_text(json.dumps(sys.argv[1:]))
if os.environ.get("GH_FAIL"):
    print("private diagnostic must not escape", file=sys.stderr)
    sys.exit(1)
if os.environ.get("GH_PAGES"):
    rows = json.loads(os.environ["GH_RESPONSE"])
    print(json.dumps(rows[:1]))
    print(json.dumps(rows[1:]))
else:
    print(os.environ["GH_RESPONSE"])
''')
        gh.chmod(0o755)
        self.issues = [dict(number=15, title="T001: Dependency"), dict(number=16, title="T002: Own task")]
        self.env = dict(os.environ, PATH=str(self.work) + os.pathsep + os.environ["PATH"],
                        GH_CALL=str(self.work / "called"))

    def gate(self, issues=None, code=None, fail=False, extra=()):
        before = self.tasks.read_bytes()
        env = dict(self.env, GH_RESPONSE=json.dumps(self.issues if issues is None else issues))
        if fail:
            env['GH_FAIL'] = '1'
        result = subprocess.run([sys.executable, str(ROOT / 'templates/state/check-tracker-issues.py'),
                                 str(self.work), '--repo', 'example/project', *extra],
                                text=True, capture_output=True, env=env)
        self.assertEqual(result.returncode, 1 if code else 0, result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['status'], 'unconfirmed' if code else 'verified')
        if code:
            self.assertEqual(data['code'], code)
        self.assertNotIn('private diagnostic', result.stdout + result.stderr)
        self.assertEqual(self.tasks.read_bytes(), before)
        return data

    def test_dependency_number_rejected_and_own_number_verified(self):
        self.tasks.write_text(self.tasks.read_text().replace('example/project#16', '#15'))
        data = self.gate(code='wrong_issue')
        self.assertEqual((data['task'], data['recorded'], data['expected']), ('T002', 15, 16))
        self.tasks.write_text(self.tasks.read_text().replace('Own task | #15', 'Own task | #16'))
        self.env['GH_PAGES'] = '1'
        self.assertEqual(self.gate()['tasks'], dict(T001=15, T002=16))

    def test_unavailable_missing_ambiguous_and_invalid_tracker(self):
        self.gate(code='tracker_unavailable', fail=True)
        self.gate(issues=self.issues[:1], code='missing_issue')
        self.gate(issues=self.issues + [dict(number=17, title='T002: Other')], code='ambiguous_issue')
        self.gate(issues=[dict(number='16', title='T002: Own')], code='invalid_tracker_response')
        # A longer task prefix and a body-like title mention must not count.
        self.gate(issues=self.issues[:1] + [dict(number=16, title='T0020: Other'),
                                         dict(number=17, title='Depends on T002: Other')], code='missing_issue')

    def test_missing_foreign_links_and_selected_task(self):
        original = self.tasks.read_text()
        for ref in ('—', 'other/project#16', 'https://github.com/other/project/issues/16'):
            self.tasks.write_text(original.replace('example/project#16', ref))
            self.gate(code='missing_or_foreign_issue')
        self.tasks.write_text(original.replace('example/project#16', 'https://github.com/example/project/issues/16'))
        self.assertEqual(self.gate(extra=('--tasks', 'T002'))['tasks'], dict(T002=16))
        self.gate(extra=('--tasks', 'T999'), code='unknown_task_selection')


if __name__ == '__main__':
    unittest.main()
