"""Tiny instruction examples, not a production runner or filesystem sandbox."""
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


class ReportContract(unittest.TestCase):
    def test_smaller_sample_is_not_better_coverage(self):
        source = (ROOT / 'skills/fabrica/SKILL.md').read_text()
        start = source.index('   **Read the machine report from your own run**')
        end = source.index('   For legacy projects without prior numbers', start)
        acceptance = source[start:end]
        for required in ('**measured-file count**', 'previous comparable acceptance',
                         'same\n   measurement scope', 'reject unexplained shrinkage',
                         'comparison unverified', 'executed/skipped/coverage/measured-file count',
                         '**one line after the\n   product result**'):
            self.assertIn(required, acceptance)
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        with tempfile.TemporaryDirectory(prefix='furca-sample-render-') as name:
            output = Path(name) / 'fabrica.md'
            output.write_text(render(source, Path(name) / 'codex', policy))
            self.assertIn(acceptance, output.read_text())
        previous = dict(measured_files=4, covered_lines=7, total_lines=10)
        current = dict(measured_files=1, covered_lines=2, total_lines=2)
        self.assertGreater(current['covered_lines'] / current['total_lines'],
                           previous['covered_lines'] / previous['total_lines'])
        def comparable(result):
            if result.get('measured_files', 0) < previous['measured_files']:
                raise ValueError('unexplained sample shrinkage or missing count')
        comparable(previous)
        for result in (current, dict(covered_lines=2, total_lines=2)):
            with self.assertRaisesRegex(ValueError, 'sample shrinkage or missing count'):
                comparable(result)

    def test_pinned_base_in_two_toy_clones(self):
        # Only disposable local repositories; no product or network history.
        with tempfile.TemporaryDirectory(prefix='furca-base-toy-') as name:
            base = Path(name)
            seed = base / 'seed'
            seed.mkdir()
            def git(copy, *args):
                return subprocess.check_output(
                    ['git', '-c', 'core.hooksPath=/dev/null',
                     '-c', 'user.name=Toy', '-c', 'user.email=toy@example.invalid',
                     '-C', str(copy), *args], text=True, stderr=subprocess.PIPE).strip()
            git(seed, 'init', '-q')
            (seed / 'legacy').write_text('old')
            git(seed, 'add', 'legacy')
            git(seed, 'commit', '-qm', 'toy base')
            pinned = git(seed, 'rev-parse', 'HEAD')
            (seed / '.check-base').write_text(pinned)
            (seed / 'legacy').write_text('new')
            git(seed, 'add', 'legacy', '.check-base')
            git(seed, 'commit', '-qm', 'toy moving base')
            moving = git(seed, 'rev-parse', 'HEAD')
            (seed / 'feature').write_text('new')
            git(seed, 'add', 'feature')
            git(seed, 'commit', '-qm', 'toy feature')
            pinned_results, moving_results = [], []
            for index, remote_base in enumerate((pinned, moving)):
                copy = base / str(index)
                git(base, 'clone', '-q', str(seed), str(copy))
                git(copy, 'update-ref', 'refs/remotes/origin/main', remote_base)
                declared = (copy / '.check-base').read_text()
                pinned_results.append(git(copy, 'diff', '--name-only', declared, 'HEAD'))
                dynamic = git(copy, 'merge-base', 'origin/main', 'HEAD')
                moving_results.append(git(copy, 'diff', '--name-only', dynamic, 'HEAD'))
            self.assertEqual(pinned_results[0], pinned_results[1])
            self.assertNotEqual(moving_results[0], moving_results[1])
            with self.assertRaisesRegex(ValueError, 'wrong changed-files scope'):
                if moving_results[1] != pinned_results[1]:
                    raise ValueError('wrong changed-files scope')
            with self.assertRaises(subprocess.CalledProcessError):
                git(seed, 'diff', '--name-only', '0' * 40, 'HEAD')

    def test_two_copies_and_outside_path_refusal(self):
        # Both copies may themselves live in the OS temporary directory.
        with tempfile.TemporaryDirectory(prefix='furca-report-toy-') as name:
            base = Path(name)
            copies = [base / 'a', base / 'b']
            for copy in copies:
                copy.mkdir()

            def scoped(copy, declared):
                output = (copy / declared).resolve()
                if not output.is_relative_to(copy.resolve()):
                    raise ValueError('output outside invocation copy')
                return output

            outputs = [scoped(copy, '.checks/run') for copy in copies]
            self.assertNotEqual(*outputs)
            for output in outputs:
                (output / 'intermediate').mkdir(parents=True)
                (output / 'report.json').write_text('{"executed": 1}')
            for invalid in (base / 'shared', outputs[1], '../shared'):
                with self.assertRaisesRegex(ValueError, 'outside invocation copy'):
                    scoped(copies[0], invalid).mkdir(parents=True, exist_ok=True)
            self.assertFalse((base / 'shared').exists())
            shutil.rmtree(scoped(copies[0], '.checks/run'))
            self.assertFalse(outputs[0].exists())
            self.assertEqual((outputs[1] / 'report.json').read_text(), '{"executed": 1}')
            self.assertTrue((outputs[1] / 'intermediate').is_dir())

    def test_declaration_survives_native_derivation(self):
        source = (ROOT / 'skills/admissio/SKILL.md').read_text()
        start = source.index('Resolve the report path')
        end = source.index('\n\n**A report format', start)
        declaration = source[start:end]
        self.assertIn('reject paths resolving outside', declaration)
        self.assertIn('measured-file count', declaration)
        self.assertIn('pinned base commit ID', declaration)
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        with tempfile.TemporaryDirectory(prefix='furca-report-render-') as name:
            output = Path(name) / 'admissio.md'
            output.write_text(render(source, Path(name) / 'codex', policy))
            self.assertIn(declaration, output.read_text())


if __name__ == '__main__':
    unittest.main()
