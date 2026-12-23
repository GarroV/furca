#!/usr/bin/env python3
"""Offline regression for block roles, project ownership and active width only."""
import contextlib
from datetime import datetime, timedelta
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = load('guard', Path(sys.argv.pop(1)) if len(sys.argv) > 1 else SOURCE / 'hooks/guard-wave-width.py')
kb = load('keep', SOURCE / 'hooks/keep-building.py')


class ContextTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'product'
        self.root.mkdir()
        self.git('init', '-q')
        self.git('-c', 'user.email=test@example.invalid', '-c', 'user.name=Fixture',
                 'commit', '-qm', 'fixture', '--allow-empty')
        self.patch = patch.dict(os.environ, {'FURCA_RUNTIME_HOME': str(self.base / 'runtime')})
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.marker = {'project': str(self.root), 'session_id': 'owner',
                       'started_at': datetime.now().isoformat()}
        self.save_marker()
        self.rows = [('T001', 'a', 'in_progress'), ('T002', 'b', 'in_progress'),
                     ('T003', 'c', 'todo'), ('T004', 'merged', 'done')]
        self.save_tasks()
        for block in ('a', 'b', 'merged', 'unrelated'):
            self.git('worktree', 'add', '-q', '-b', 'feat/' + block,
                     str(self.base / ('product-' + block)))
        self.git('worktree', 'add', '-q', '-b', 'orca-window', str(self.base / 'orca-window'))

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True,
                              capture_output=True, text=True).stdout

    def save_marker(self):
        kb.write_marker(kb.marker_path(self.root), self.marker)

    def save_tasks(self):
        (self.root / 'tasks.md').write_text(''.join(
            f'| {tid} | {block} | — | {status} | Task | — | 1 |\n'
            for tid, block, status in self.rows))

    def call(self, role='artifex', prompt='T003', free=90, **changes):
        payload = {'tool_name': 'Agent', 'cwd': str(self.root), 'session_id': 'owner',
                   'tool_input': {'prompt': prompt}}
        if role is not None:
            payload['tool_input']['subagent_type'] = role
        payload.update(changes)
        out = io.StringIO()
        with patch.object(guard, 'load_keep_building', return_value=kb), \
                patch.object(guard, 'setting', return_value='2'), \
                patch.object(guard, 'free_memory_pct', return_value=free), \
                patch('sys.stdin', io.StringIO(json.dumps(payload))), contextlib.redirect_stdout(out):
            guard.main()
        return json.loads(out.getvalue())['hookSpecificOutput'] if out.getvalue() else {}

    def test_general_roles_ignore_foreign_width_and_placeholders(self):
        for role in ('faber', 'cursor', 'Explore', 'general-purpose', 'unknown-role', None,
                     'norma', 'optio', 'exploratio', 'lector'):
            with self.subTest(role=role):
                self.assertEqual({}, self.call(role, 'T003 {{example}}'))

    def test_real_overflow_is_denied_including_hard_role(self):
        for role in ('artifex', 'artifex-hard'):
            with self.subTest(role=role):
                self.assertEqual('deny', self.call(role)['permissionDecision'])

    def test_existing_and_new_block_at_limit_allowed(self):
        self.assertEqual('allow', self.call(prompt='T001')['permissionDecision'])
        self.rows[1] = ('T002', 'b', 'done')
        self.save_tasks()
        self.assertEqual('allow', self.call()['permissionDecision'])

    def test_unrelated_merged_and_orca_copies_do_not_consume_slots(self):
        self.assertEqual({'a', 'b'}, guard.live_block_copies(self.root))
        self.rows[:2] = [('T001', 'a', 'done'), ('T002', 'b', 'done')]
        self.save_tasks()
        self.assertEqual('allow', self.call()['permissionDecision'])

    def test_no_project_guess_from_prompt_or_missing_cwd(self):
        other = self.base / 'other'
        other.mkdir()
        self.assertEqual({}, self.call(cwd=str(other), prompt=str(self.root) + ' T003'))
        self.assertEqual({}, self.call(cwd=None, prompt=str(self.root) + ' T003'))

    def test_wrong_owner_and_missing_session(self):
        self.assertEqual({}, self.call(session_id='investigator'))
        self.assertEqual({}, self.call(session_id=None))

    def test_stale_released_or_mismatched_marker(self):
        for change in ({'started_at': (datetime.now()-timedelta(days=8)).isoformat()},
                       {'released_reason': 'stopped'}, {'released_at': datetime.now().isoformat()},
                       {'project': '/another'}, {'session_id': None}, {'started_at': 'invalid'}):
            with self.subTest(change=change):
                original = self.marker.copy()
                self.marker.update(change)
                self.save_marker()
                self.assertEqual({}, self.call())
                self.marker = original

    def test_low_memory_refuses_only_real_block(self):
        self.assertEqual('deny', self.call(prompt='T001', free=10)['permissionDecision'])
        self.assertEqual({}, self.call('faber', free=10))

    def test_unknown_brief_still_consumes_one_slot(self):
        self.assertEqual('deny', self.call(prompt='no task ids')['permissionDecision'])

    def test_block_placeholder_refused_even_outside_build(self):
        self.assertEqual('deny', self.call('artifex-hard', '{{ports}}', session_id='other')['permissionDecision'])


if __name__ == '__main__':
    unittest.main()
