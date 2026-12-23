#!/usr/bin/env python3
"""Bounded temporary-repo flow: no third-party installs or services."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HELPER = Path(os.environ.get('FURCA_READINESS_HELPER', Path(__file__).resolve().parents[1] / 'skills/fabrica/worktree-readiness.py'))


class Readiness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-q')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        (self.root / '.furca').mkdir()
        (self.root / 'fixture.lock').write_text('locked\n')
        self.config = {'lockfiles': ['fixture.lock'], 'timeoutSeconds': 3,
                       'bootstrap': [sys.executable, '-c', "from pathlib import Path; Path('deps').touch()"],
                       'check': [sys.executable, '-c', "from pathlib import Path; Path('check-started').touch(); assert Path('deps').exists()"]}
        self.save()
        self.git('add', 'fixture.lock', '.furca/worktree-setup.json')
        self.git('commit', '-qm', 'Fixture')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], env=self.env, text=True).strip()

    def save(self):
        (self.root / '.furca/worktree-setup.json').write_text(json.dumps(self.config))

    def run_flow(self, ready):
        self.save()
        result = subprocess.run([sys.executable, str(HELPER), str(self.root)], env=self.env,
                                capture_output=True, text=True, timeout=12)
        status = json.loads(result.stdout)
        receipt = json.loads(Path(status['receipt']).read_text())
        self.assertEqual(result.returncode, 0 if ready else 1, result.stderr + str(receipt))
        self.assertEqual(receipt['ready'], ready)
        return receipt

    def test_locked_success(self):
        receipt = self.run_flow(True)
        self.assertTrue(receipt['bootstrap']['started'])
        self.assertTrue(receipt['check']['started'])
        self.assertTrue((self.root / 'check-started').exists())

    def test_missingDeps(self):
        self.config['bootstrap'] = [sys.executable, '-c', 'pass']
        receipt = self.run_flow(False)
        self.assertTrue(receipt['check']['started'])
        self.assertTrue((self.root / 'check-started').exists())

    def test_bootstrap_failure_overwrites_success(self):
        self.run_flow(True)
        (self.root / 'check-started').unlink()
        self.config['bootstrap'] = [sys.executable, '-c', 'raise SystemExit(7)']
        receipt = self.run_flow(False)
        self.assertEqual(receipt['bootstrap']['exitCode'], 7)
        self.assertFalse(receipt['check']['started'])
        self.assertFalse((self.root / 'check-started').exists())

    def hooks(self):
        hook = self.root / '.githooks/pre-push'
        hook.parent.mkdir()
        hook.write_text('#!/bin/sh\nexit 0\n')
        hook.chmod(0o755)

    def test_ignoreScripts(self):
        self.hooks()  # bootstrap only materializes deps, never runs prepare
        self.assertEqual(self.run_flow(True)['hooks'], 'active')
        self.assertEqual(self.git('config', '--local', '--get', 'core.hooksPath'), '.githooks')

    def test_foreignHooks(self):
        self.hooks()
        foreign = self.root / 'foreign-hooks'
        foreign.mkdir()
        hook = foreign / 'pre-push'
        hook.write_bytes(b'foreign hook bytes\n')
        self.git('config', 'core.hooksPath', str(foreign))
        config = (self.root / '.git/config').read_bytes()
        receipt = self.run_flow(False)
        self.assertFalse(receipt['bootstrap']['started'])
        self.assertEqual((self.root / '.git/config').read_bytes(), config)
        self.assertEqual(hook.read_bytes(), b'foreign hook bytes\n')

    def test_foreignGlobal_without_hookdir(self):
        global_config = self.root / 'global-config'
        global_config.write_text('[core]\n hooksPath = /foreign/global-hooks\n')
        self.env['GIT_CONFIG_GLOBAL'] = str(global_config)
        before = global_config.read_bytes()
        receipt = self.run_flow(False)
        self.assertFalse(receipt['bootstrap']['started'])
        self.assertEqual(global_config.read_bytes(), before)
        self.assertEqual(self.git('config', '--get', 'core.hooksPath'), '/foreign/global-hooks')

    def test_linked_worktree_receipt_and_hooks(self):
        self.hooks()
        self.git('add', '.githooks/pre-push')
        self.git('commit', '-qm', 'Fixture hooks')
        original = self.root
        linked = self.root / 'linked'
        self.git('worktree', 'add', '-qb', 'fixture-branch', str(linked))
        self.root = linked
        receipt = self.run_flow(True)
        self.assertEqual(receipt['root'], str(linked.resolve()))
        self.assertTrue((original / '.git/worktrees/linked/furca-readiness.json').exists())
        self.assertFalse((original / '.git/furca-readiness.json').exists())
        self.assertEqual(self.git('config', '--get', 'core.hooksPath'), '.githooks')

    def test_timeout(self):
        self.config['timeoutSeconds'] = 1
        self.config['check'] = [sys.executable, '-c', 'import time; time.sleep(5)']
        receipt = self.run_flow(False)
        self.assertTrue(receipt['check']['started'])
        self.assertTrue(receipt['check']['timedOut'])

    def test_lock_mutation(self):
        self.config['bootstrap'] = [sys.executable, '-c', "from pathlib import Path; Path('fixture.lock').write_text('changed')"]
        self.assertFalse(self.run_flow(False)['check']['started'])

    def test_check_not_executable(self):
        self.config['check'] = ['./missing-runner']
        self.assertFalse(self.run_flow(False)['check']['started'])


if __name__ == '__main__':
    unittest.main()
