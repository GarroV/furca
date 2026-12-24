"""Bounded consumer-state checks on disposable documents, never real blocks."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/codex'))
from render import render


class BlockRegistration(unittest.TestCase):
    def test_task_only_ghost_reference_and_existing_block(self):
        with tempfile.TemporaryDirectory(prefix='furca-ghost-task-') as name:
            project = Path(name) / 'synthetic project'
            shutil.copytree(ROOT / 'test/fixtures/toy-project', project)
            docs = project / 'docs/furca'
            plan = (docs / 'plan.md').read_bytes()
            tasks = project / 'tasks.md'
            original = tasks.read_text()
            for block, expected in (('ghost', [0, 1]), ('api', [0, 0])):
                tasks.write_text(original + f'\n| T007 | {block} | — | todo | Synthetic task-only addition | — | 1 |\n')
                results = [subprocess.run(['bash', str(ROOT / 'test' / script), str(project)],
                                         capture_output=True, text=True, timeout=30)
                           for script in ('package.test.sh', 'state-format.test.sh')]
                self.assertEqual([r.returncode for r in results], expected)
                self.assertEqual((docs / 'plan.md').read_bytes(), plan)
                self.assertFalse((docs / 'blocks/ghost.md').exists())
                if block == 'ghost':
                    self.assertIn('блок ghost есть в графе задач, но не объявлен', results[1].stdout)
                # Simulated decisions only; no consumer tasks or roles are launched.
                permitted = ['affected dispatch', 'wave closure'] if all(r.returncode == 0 for r in results) else []
                self.assertEqual(permitted, [] if block == 'ghost' else ['affected dispatch', 'wave closure'])
                print(f'synthetic task-only block={block}: package/state={expected}; '
                      f'simulated permitted boundaries={permitted}; plan unchanged')

    def test_real_project_arguments_at_registration_boundary(self):
        with tempfile.TemporaryDirectory(prefix='furca-registration-') as name:
            project = Path(name) / 'synthetic project'
            shutil.copytree(ROOT / 'test/fixtures/toy-project', project)
            docs = project / 'docs/furca'
            block = (docs / 'blocks/api.md').read_text()
            plan = docs / 'plan.md'
            tasks = project / 'tasks.md'
            # An independent ready block remains unchanged throughout the cases.
            (docs / 'blocks/steady.md').write_text(block.replace('api', 'steady'))
            plan.write_text(plan.read_text() + '\nBlock `steady`: independent fixture work.\n')
            tasks.write_text(tasks.read_text() + '\n| T007 | steady | — | todo | Synthetic independent work | — | 1 |\n')
            initial_plan, initial_tasks = plan.read_text(), tasks.read_text()

            def checks():
                return [subprocess.run(['bash', str(ROOT / 'test' / test), str(project)],
                                       capture_output=True, text=True, timeout=30)
                        for test in ('package.test.sh', 'state-format.test.sh')]

            self.assertEqual([r.returncode for r in checks()], [0, 0])
            (docs / 'blocks/late.md').write_text(block.replace('api', 'late'))
            for registered_plan, registered_task, expected in (
                    (False, False, [1, 1]), (True, False, [0, 1]),
                    (False, True, [1, 0]), (True, True, [0, 0])):
                plan.write_text(initial_plan + ('\nBlock `late`: synthetic addition.\n' if registered_plan else ''))
                tasks.write_text(initial_tasks + ('\n| T008 | late | — | todo | Synthetic addition | — | 1 |\n'
                                                 if registered_task else ''))
                results = checks()
                self.assertEqual([r.returncode for r in results], expected)
                for result in results:
                    if result.returncode:
                        self.assertIn('late', result.stdout)
                # Simulated scheduling only: no role or consumer process is launched.
                simulated_launches = ['late'] if all(r.returncode == 0 for r in results) else []
                self.assertEqual(simulated_launches, ['late'] if expected == [0, 0] else [])
                self.assertIn('| T007 | steady | — | todo |', tasks.read_text())
                print(f'synthetic registration plan={registered_plan} task={registered_task}: '
                      f'package/state={expected}, affected simulated launches={simulated_launches}; '
                      'independent steady remains ready')

    def test_boundary_rule_survives_existing_renderer(self):
        source = (ROOT / 'skills/fabrica/SKILL.md').read_text()
        rule = source.split('### Mid-build block registration\n', 1)[1].split('\n## Step 2', 1)[0]
        self.assertIn('test/package.test.sh', rule)
        self.assertIn('test/state-format.test.sh', rule)
        self.assertIn('before affected dispatch or acceptance', rule)
        self.assertIn('unrelated ready blocks', rule)
        self.assertIn('adding a task row or changing its', rule)
        self.assertIn('even when no block file or plan entry changed', rule)
        self.assertIn('close that same wave until', rule)
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        with tempfile.TemporaryDirectory(prefix='furca-registration-render-') as name:
            for runtime in ('claude', 'codex'):
                output = Path(name) / (runtime + '.md')
                output.write_text(source if runtime == 'claude' else render(source, Path(name), policy))
                self.assertIn(rule, output.read_text())


if __name__ == '__main__':
    unittest.main()
