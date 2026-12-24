"""Bounded installer fixtures: hook ordering, idempotence and no-write refusal."""
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ('PreToolUse', 'SubagentStart', 'SubagentStop')


def tree_state(root):
    return {str(p.relative_to(root)): (stat.S_IMODE(p.stat().st_mode), p.read_bytes())
            for p in root.rglob('*') if p.is_file()}


class HookOrder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.codex = self.home / 'codex'
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.codex),
                        PYTHONDONTWRITEBYTECODE='1')

    def install(self, success=True):
        result = subprocess.run(['bash', str(ROOT/'install.sh'), '--runtime', 'codex'],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result

    def load(self):
        return json.loads((self.codex/'hooks.json').read_text())

    def save(self, data):
        (self.codex/'hooks.json').write_text(json.dumps(data, indent=2)+'\n')

    def test_fresh_and_sandwiched_updates(self):
        self.install()
        data = self.load()
        self.assertEqual(set(data['hooks']), {'Stop', *EVENTS})
        self.assertTrue(all(len(g) == 1 for g in data['hooks'].values()))
        before = {'matcher': 'before', 'hooks': [{'type': 'command', 'command': 'echo before'}]}
        after = {'matcher': 'after', 'hooks': [{'type': 'command', 'command': 'echo after'}]}
        expected = copy.deepcopy(data)
        data['owner_setting'] = expected['owner_setting'] = {'keep': [True, 7]}
        for event in EVENTS:
            expected['hooks'][event] = [before, copy.deepcopy(data['hooks'][event][0]), after]
            stale = copy.deepcopy(data['hooks'][event][0])
            stale['matcher'] = 'old matcher'
            stale['hooks'][0]['command'] = 'python /old/hook.py # furca-codex'
            data['hooks'][event] = [before, stale, after]
        # An empty foreign group must not disappear during an update.
        data['hooks']['OwnerEvent'] = expected['hooks']['OwnerEvent'] = [{}]
        self.save(data)
        protected = {str(p):p.read_bytes() for p in
                     (self.codex/'furca/profile.md', self.codex/'furca/models.json')}
        self.install()
        self.assertEqual(self.load(), expected)
        for p, contents in protected.items():
            self.assertEqual(Path(p).read_bytes(), contents)
        once = tree_state(self.home)
        self.install()
        self.assertEqual(tree_state(self.home), once)

    def test_ambiguous_identity_refuses_without_writes(self):
        self.install()
        original = self.load()
        for case in ('duplicate-group', 'mixed-group', 'duplicate-hook', 'unexpected-event'):
            with self.subTest(case=case):
                data = copy.deepcopy(original)
                group = data['hooks']['PreToolUse'][0]
                if case == 'duplicate-group':
                    data['hooks']['PreToolUse'].append(copy.deepcopy(group))
                elif case == 'mixed-group':
                    group['hooks'].append({'type': 'command', 'command': 'echo foreign'})
                elif case == 'duplicate-hook':
                    group['hooks'].append(copy.deepcopy(group['hooks'][0]))
                else:
                    data['hooks']['OwnerEvent'] = [copy.deepcopy(group)]
                self.save(data)
                before = tree_state(self.home)
                result = self.install(False)
                self.assertIn('ambiguous FURCA hook ownership', result.stderr)
                self.assertEqual(tree_state(self.home), before)

    def test_fresh_failure_does_not_create_payload(self):
        self.codex.mkdir()
        self.save({'owner_setting': True, 'hooks': {'PreToolUse': [{
            'hooks': [{'command': 'old # furca-codex'}, {'command': 'echo foreign'}]}]}})
        before = tree_state(self.home)
        self.install(False)
        self.assertEqual(tree_state(self.home), before)
        self.assertFalse((self.codex/'furca').exists())

    def test_claude_noop_preserves_settings_bytes(self):
        command = ['bash', str(ROOT/'install.sh'), '--runtime', 'claude']
        subprocess.run(command, env=self.env, capture_output=True, check=True)
        settings = self.home/'.claude/settings.json'
        data = json.loads(settings.read_text())
        data['owner_setting'] = {'keep': True}
        # Formatting is independent owner data as well.
        settings.write_text(json.dumps(data, separators=(',', ':'))+'\n')
        before = tree_state(self.home)
        subprocess.run(command, env=self.env, capture_output=True, check=True)
        self.assertEqual(tree_state(self.home), before)


if __name__ == '__main__':
    unittest.main()
