#!/usr/bin/env python3
"""Bounded routing acceptance; every gh invocation is isolated and recorded."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get("FURCA_TRACKER_TEST_ROOT", Path(__file__).resolve().parents[1]))


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        (self.work / '.furca').mkdir()
        (self.work / 'body').write_text('Neutral task description')
        (self.work / 'tasks.md').write_text('| id | issue |\n|---|---|\n| T001 | #15 |\n| T002 | #16 |\n')
        self.config = dict(repository='example/product', tracker='example/backlog', project_label='project:product')
        self.issues = [dict(number=15, title='T001: Dependency', labels=[dict(name='project:product')]),
                       dict(number=16, title='T002: Own', labels=[dict(name='project:product')]),
                       dict(number=99, title='T002: Other project', labels=[dict(name='project:other')])]
        gh = self.work / 'gh'
        gh.write_text('''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
with pathlib.Path(os.environ['CALLS']).open('a') as f:
    f.write(json.dumps(args) + '\\n')
if args[:2] == ['repo', 'view']:
    if os.environ.get('FAIL') == args[2]:
        print('private diagnostic', file=sys.stderr)
        sys.exit(1)
    print(json.dumps(dict(visibility=json.loads(os.environ['VIS'])[args[2]])))
elif args[0] == 'api':
    rows = json.loads(os.environ['ISSUES'])
    print(json.dumps(rows[:1]))
    print(json.dumps(rows[1:]))
elif args[:2] == ['issue', 'create']:
    print('https://github.com/example/backlog/issues/100')
else:
    sys.exit(2)
''')
        gh.chmod(0o755)
        self.vis = {'example/product': 'PUBLIC', 'example/backlog': 'PRIVATE'}

    def run_command(self, action, code=None, fail=None, extra=()):
        (self.work / '.furca/tracker.json').write_text(json.dumps(self.config))
        calls_path = self.work / 'calls'
        calls_path.write_text('')
        env = dict(os.environ, PATH=str(self.work) + os.pathsep + os.environ['PATH'],
                   CALLS=str(calls_path), VIS=json.dumps(self.vis), ISSUES=json.dumps(self.issues))
        if fail:
            env['FAIL'] = fail
        script, args = ('check-tracker-issues.py', []) if action == 'check' else ('tracker.py', [action])
        if action == 'create':
            args += ['--title', 'T002: Own', '--body-file', str(self.work / 'body')]
        before = (self.work / 'tasks.md').read_bytes()
        result = subprocess.run([sys.executable, str(ROOT / 'templates/state' / script),
                                 str(self.work), *args, *extra], capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 1 if code else 0, result.stdout + result.stderr)
        self.assertNotIn('private diagnostic', result.stdout + result.stderr)
        data = json.loads(result.stdout)
        if code:
            self.assertEqual(data['code'], code)
        self.assertEqual(before, (self.work / 'tasks.md').read_bytes())
        calls = [json.loads(line) for line in calls_path.read_text().splitlines()]
        return data, calls

    def test_public_all_operations_use_tracker_and_project(self):
        for action in ('list', 'create', 'check', 'summary'):
            with self.subTest(action=action):
                data, calls = self.run_command(action)
                if action == 'create':
                    self.assertEqual(calls[-1][2:4], ['--repo', 'example/backlog'])
                    self.assertEqual(calls[-1][-2:], ['--label', 'project:product'])
                else:
                    self.assertIn('repos/example/backlog/issues?', calls[-1][-1])
                    self.assertIn('&labels=project%3Aproduct', calls[-1][-1])
                if action == 'summary':
                    self.assertEqual(data['open_issues'], 2)
                    self.assertIn('state=open', calls[-1][-1])
                elif action == 'list':
                    self.assertEqual([i['number'] for i in data['issues']], [15, 16])
                elif action == 'check':
                    self.assertEqual(data['tasks'], dict(T001=15, T002=16))

    def test_private_all_operations_use_own_repository(self):
        self.issues = self.issues[:2]
        self.vis['example/product'] = 'PRIVATE'
        self.config.update(tracker='example/product', project_label=None)
        for action in ('list', 'create', 'check', 'summary'):
            data, calls = self.run_command(action)
            if action == 'create':
                self.assertEqual(calls[-1][2:4], ['--repo', 'example/product'])
                self.assertNotIn('--label', calls[-1])
            else:
                self.assertIn('repos/example/product/issues?', calls[-1][-1])
                self.assertNotIn('&labels=', calls[-1][-1])

    def test_unknown_and_unavailable_stop_before_issue_operations(self):
        for action in ('list', 'create', 'check', 'summary'):
            for repo in self.vis:
                with self.subTest(action=action, repo=repo):
                    previous = self.vis[repo]
                    self.vis[repo] = 'UNKNOWN'
                    _, calls = self.run_command(action, code='visibility_unknown')
                    self.vis[repo] = previous
                    self.assertTrue(all(c[:2] == ['repo', 'view'] for c in calls))
                    _, calls = self.run_command(action, code='tracker_unavailable', fail=repo)
                    self.assertTrue(all(c[:2] == ['repo', 'view'] for c in calls))

    def test_missing_config_blocks_without_gh(self):
        self.config = {}
        for action in ('list', 'create', 'check', 'summary'):
            _, calls = self.run_command(action, code='invalid_tracker_config')
            self.assertEqual(calls, [])

    def test_own_id_label_and_unsafe_config(self):
        (self.work / 'tasks.md').write_text('| id | issue |\n|---|---|\n| T002 | #15 |\n')
        data, _ = self.run_command('check', code='wrong_issue')
        self.assertEqual(data['expected'], 16)
        self.issues[1]['labels'] = [dict(name='project:other')]
        self.run_command('check', code='missing_issue')
        self.config['project_label'] = None
        _, calls = self.run_command('create', code='unsafe_tracker')
        self.assertTrue(all(c[:2] == ['repo', 'view'] for c in calls))
        self.config['project_label'] = 'project:product'
        self.run_command('check', code='tracker_mismatch', extra=('--repo', 'example/product'))
        self.vis['example/backlog'] = 'PUBLIC'
        self.run_command('create', code='unsafe_tracker')


if __name__ == '__main__':
    unittest.main()
