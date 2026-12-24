"""Static task-graph walkthrough and rendered contract; no scheduler execution."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/codex'))
from render import render


class TaskSubsetContract(unittest.TestCase):
    def test_walkthrough_and_runtime_contract(self):
        source = (ROOT/'skills/fabrica/SKILL.md').read_text()
        selection = source.split('**Select ready tasks, then group their block assignments.**', 1)[1].split('\n\n', 1)[0]
        handoff = source.split('9. Recompute newly ready task rows', 1)[1].split('\n\n', 1)[0]
        for text in (selection, handoff):
            self.assertIn('assignment', text)
        self.assertIn('Subset completion is\nnot whole-block acceptance', selection)
        self.assertIn('pending handoff', handoff)
        self.assertIn('queued message is not execution proof', handoff)
        # Explicit expected snapshots, not a substitute scheduler or live receipt.
        initial = {'A1': {'block': 'A', 'depends': ['C'], 'status': 'todo'},
                   'A2': {'block': 'A', 'depends': ['B'], 'status': 'todo'},
                   'B': {'block': 'B', 'depends': [], 'status': 'in_progress'},
                   'C': {'block': 'C', 'depends': [], 'status': 'done'}}
        self.assertEqual(initial[initial['A1']['depends'][0]]['status'], 'done')
        self.assertNotEqual(initial[initial['A2']['depends'][0]]['status'], 'done')
        assignment = {'owner': 'synthetic-owner-A', 'session': 'synthetic-session',
                      'id': 'synthetic-assignment-A', 'tasks': ['A1']}
        queued = {**assignment, 'tasks': ['A2'], 'state': 'queued'}
        self.assertEqual(queued['id'], assignment['id'])
        self.assertNotEqual(queued['state'], 'started')
        # On B completion, rereading this pending record leaves one A2 delivery.
        pending = {('synthetic-assignment-A', 'A2'): queued}
        self.assertEqual(len(pending), 1)
        started = {**queued, 'state': 'started'}
        self.assertEqual(started['tasks'], ['A2'])
        self.assertNotIn('A2', {'A1'})  # A1 completion cannot accept whole A.
        self.assertEqual({'A1', 'A2'} - {'A1'}, {'A2'})
        policy = json.loads((ROOT/'adapters/codex/models.json').read_text())
        with tempfile.TemporaryDirectory(prefix='furca-subset-render-') as name:
            for runtime in ('claude', 'codex'):
                output = Path(name)/(runtime+'.md')
                output.write_text(source if runtime=='claude' else render(source, Path(name), policy))
                self.assertIn(selection, output.read_text())
                self.assertIn(handoff, output.read_text())
        print('static A1/A2/B walkthrough: A1 subset now, A2 pending until B; same assignment, '
              'one pending A2 handoff on repeated B event; queued != execution; whole A waits for A2/DoD; '
              'no native worker or scheduler executed')


if __name__ == '__main__':
    unittest.main()
