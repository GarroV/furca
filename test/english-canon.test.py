"""Focused checks for English command rendering and intake compatibility."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'adapters/codex'))
from render import render


class EnglishCanon(unittest.TestCase):
    def setUp(self):
        self.home = Path('/synthetic-codex')
        self.policy = json.loads((ROOT/'adapters/codex/models.json').read_text())

    def test_translated_fabrica_keeps_native_boundaries(self):
        source = (ROOT/'skills/fabrica/SKILL.md').read_text()
        generated = render(source, self.home, self.policy)
        self.assertIn('5a. **Codex context.**', generated)
        self.assertNotIn("'.claude'/'settings.json'", generated)
        self.assertNotIn('CLAUDE_CODE_AUTO_COMPACT_WINDOW', generated)
        self.assertIn('--start . "$CODEX_THREAD_ID"', generated)
        self.assertIn('launch native role `artifex-hard`', generated)
        self.assertIn('next launch uses native role `artifex-hard`', generated)
        self.assertNotIn('A nonempty profile `agent_models.block_agent` overrides', generated)
        self.assertNotIn('subagent_type:', generated)
        self.assertNotIn('`Monitor`', generated)
        self.assertIn('blocked secret-transfer: adapter gap', generated)
        self.assertIn('127.0.0.1:<порт>:127.0.0.1:<порт>', generated)
        self.assertIn('relative `./t.sock`', generated)

    def test_other_translated_commands_keep_profile_paths(self):
        for name in ('ordo', 'cursus'):
            with self.subTest(name=name):
                source = (ROOT/f'skills/{name}/SKILL.md').read_text()
                generated = render(source, self.home, self.policy)
                self.assertIn(f'{self.home}/furca/profile.md', generated)
                self.assertNotIn('~/.claude/', generated)
                self.assertIn('English fallback', source)

    def test_intake_branches_and_examples(self):
        source = (ROOT/'templates/intake.md').read_text()
        headings = set(re.findall(r'^#{2,3} .+$', source, re.M))
        header = '| available? | resource | variable name | value location | smoke command | result |'
        self.assertEqual(source.count(header), 9)
        self.assertEqual(re.findall(r'^### E(\d)\.', source, re.M), list('123456789'))
        for rel in ('test/fixtures/toy-project/intake.md', 'test/fixtures/intake-brownfield.md'):
            fixture = (ROOT/rel).read_text()
            with self.subTest(fixture=rel):
                self.assertEqual(set(re.findall(r'^#{2,3} .+$', fixture, re.M)), headings)
                self.assertEqual(fixture.count(header), 9)
        brownfield = (ROOT/'test/fixtures/intake-brownfield.md').read_text()
        self.assertIn('no verification on the live database', brownfield)
        self.assertIn('❌ (expired token)', brownfield)
        self.assertIn('4012', brownfield)
        self.assertIn('**Skipped: supplied mockups', brownfield)


if __name__ == '__main__':
    unittest.main()
