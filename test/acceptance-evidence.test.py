"""Synthetic method proofs only; never mutate a product checkout or its cache."""
import hashlib
import json
import os
from pathlib import Path
import py_compile
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/codex'))
from render import render


def digest(data):
    return hashlib.sha256(data).digest()


def mutate(path, saved, target, replacement):
    current = path.read_bytes()
    if digest(current) != digest(saved):
        raise ValueError('concurrent source delta')
    if not target or current.count(target) != 1:
        raise ValueError('expected exactly one target')
    changed = current.replace(target, replacement, 1)
    if changed == current:
        raise ValueError('unchanged bytes')
    path.write_bytes(changed)
    return digest(changed)


def restore(path, saved, expected):
    if digest(path.read_bytes()) != expected:
        raise ValueError('concurrent source delta; preserve source and private copy')
    path.write_bytes(saved)
    if digest(path.read_bytes()) != digest(saved):
        raise ValueError('restore hash mismatch')


class CorruptionMethod(unittest.TestCase):
    def test_timestamp_cache_baseline_and_fresh_namespace(self):
        with tempfile.TemporaryDirectory(prefix='furca-corruption-') as name:
            root = Path(name)
            source = root / 'sample.py'
            saved = b'VALUE = 1\n'
            source.write_bytes(saved)
            os.utime(source, (1700000000, 1700000000))
            original_stat = source.stat()
            # Force timestamp invalidation irrespective of SOURCE_DATE_EPOCH.
            py_compile.compile(str(source), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
            env = os.environ.copy()
            for key in ('PYTHONPYCACHEPREFIX', 'PYTHONDONTWRITEBYTECODE', 'PYTHONPATH'):
                env.pop(key, None)

            def read(extra):
                return subprocess.check_output(
                    [sys.executable, '-c', 'import sample; print(sample.VALUE)'],
                    cwd=root, env={**env, **extra}, text=True).strip()

            self.assertEqual(read({}), '1')
            changed_hash = mutate(source, saved, b'1', b'2')
            os.utime(source, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
            self.assertEqual(source.stat().st_size, original_stat.st_size)
            self.assertEqual(source.stat().st_mtime_ns, original_stat.st_mtime_ns)
            self.assertEqual(read({}), '1')  # stale baseline, deliberately wrong
            self.assertEqual(read({'PYTHONDONTWRITEBYTECODE': '1'}), '1')
            # Allocate an unused private namespace for every relevant invocation.
            for _ in range(2):
                with tempfile.TemporaryDirectory(dir=root) as cache:
                    self.assertEqual(read({'PYTHONPYCACHEPREFIX': cache}), '2')
            restore(source, saved, changed_hash)
            self.assertEqual(digest(source.read_bytes()), digest(saved))
            print('synthetic timestamp cache: stale=1, dontwrite=1, fresh=2; exact restore passed')

    def test_invalid_mutations_do_not_write(self):
        with tempfile.TemporaryDirectory() as name:
            source = Path(name) / 'sample.py'
            for saved, target, replacement in ((b'x', b'z', b'y'),
                                                (b'xx', b'x', b'y'),
                                                (b'x', b'x', b'x')):
                source.write_bytes(saved)
                with self.assertRaises(ValueError):
                    mutate(source, saved, target, replacement)
                self.assertEqual(source.read_bytes(), saved)

    def test_concurrent_delta_refuses_mutation_and_restore(self):
        with tempfile.TemporaryDirectory() as name:
            source = Path(name) / 'sample.py'
            saved = b'VALUE = 1\n'
            source.write_bytes(b'other edit\n')
            with self.assertRaisesRegex(ValueError, 'concurrent source delta'):
                mutate(source, saved, b'1', b'2')
            self.assertEqual(source.read_bytes(), b'other edit\n')
            source.write_bytes(saved)
            expected = mutate(source, saved, b'1', b'2')
            source.write_bytes(b'concurrent edit\n')
            with self.assertRaisesRegex(ValueError, 'concurrent source delta'):
                restore(source, saved, expected)
            self.assertEqual(source.read_bytes(), b'concurrent edit\n')
            self.assertEqual(saved, b'VALUE = 1\n')


class ObservableMutationMethod(unittest.TestCase):
    def test_behavior_before_test_verdict(self):
        with tempfile.TemporaryDirectory(prefix='furca-observable-') as name:
            root = Path(name)
            source = root / 'sample.py'
            saved = b'def value():\n    return 1\n# unused A\n'
            source.write_bytes(saved)
            verdicts = []

            def run(code):
                with tempfile.TemporaryDirectory(dir=root) as cache:
                    env = {**os.environ, 'PYTHONPYCACHEPREFIX': cache}
                    env.pop('PYTHONPATH', None)
                    return subprocess.run([sys.executable, '-c', code], cwd=root,
                                          env=env, capture_output=True, text=True)

            baseline = run('import sample; print(sample.value())').stdout
            self.assertEqual(baseline.strip(), '1')
            for target, replacement, effective in ((b'unused A', b'unused B', False),
                                                     (b'return 1', b'return 2', True)):
                expected = saved.replace(target, replacement, 1)
                changed = mutate(source, saved, target, replacement)
                try:
                    self.assertEqual(source.read_bytes(), expected)  # intended location
                    observed = run('import sample; print(sample.value())').stdout
                    if not effective:
                        with self.assertRaisesRegex(ValueError, 'ineffective mutation'):
                            if observed == baseline:
                                raise ValueError('ineffective mutation; no test verdict')
                        self.assertEqual(verdicts, [])
                    else:
                        self.assertNotEqual(observed, baseline)
                        self.assertEqual(observed.strip(), '2')
                        verdicts.append(run('import sample; assert sample.value() == 1').returncode)
                        self.assertNotEqual(verdicts[-1], 0)
                finally:
                    restore(source, saved, changed)
                self.assertEqual(digest(source.read_bytes()), digest(saved))
            print('synthetic value() scenario: irrelevant edit 1 -> 1 refused before verdict; '
                  'effective edit 1 -> 2, test red; exact restores passed')


class MeasurementMethod(unittest.TestCase):
    def test_threshold_false_zero_and_scoped_recount(self):
        labels = ['hit', 'needle', 'background']
        qualifying = {'hit', 'needle'}
        threshold = 6
        retained = [s for s in labels if len(s) > threshold]
        discarded = [s for s in labels if len(s) <= threshold]
        filtered_count = sum(s in qualifying for s in retained)
        self.assertEqual(filtered_count, 0)  # false if reported for all labels
        self.assertIn('needle', discarded)  # exactly at the discarded boundary
        self.assertIn('hit', discarded)     # shorter qualifying element
        independent_count = len(set(labels) & qualifying)
        self.assertEqual(independent_count, 2)
        self.assertEqual(sum(s in qualifying for s in discarded), 2)
        print('synthetic fixture: 2 qualifying labels in all 3 fixture labels; '
              '0 qualifying labels in the retained length > 6 subset')
        # A row and a label are different units even when both counts are right.
        rows = [['hit', 'needle'], ['background']]
        self.assertEqual(sum(any(s in qualifying for s in row) for row in rows), 1)
        self.assertNotEqual(independent_count, 1)


class DerivedCorrespondence(unittest.TestCase):
    def test_evidence_rules_survive_renderer_in_private_outputs(self):
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        rules = {
            'skills/fabrica/SKILL.md': (
                '   **For an explicitly invoked corruption check**',
                'references/direct-consumers.md#corruption-check-isolation).'),
            'templates/block-agent-brief.md': (
                'For an explicitly invoked corruption check,',
                '`<forge_home>/skills/fabrica/references/direct-consumers.md#corruption-check-isolation`.'),
        }
        with tempfile.TemporaryDirectory(prefix='furca-evidence-render-') as name:
            for rel, (start, end) in rules.items():
                source = (ROOT / rel).read_text()
                rule = source[source.index(start):source.index(end) + len(end)]
                self.assertIn('PYTHONPYCACHEPREFIX', rule)
                self.assertIn('concurrent', rule)
                measurement_start = source.index('**Scope measurement claims.**')
                measurement_end = source.index('#scoped-measurement', measurement_start)
                measurement = source[measurement_start:measurement_end]
                for term in ('discarded', 'boundary', 'subject/object', 'unit',
                             'scope', 'denominator', 'same result line' if rel.startswith('templates')
                             else 'same\n   result line'):
                    self.assertIn(term, measurement)
                for runtime in ('claude', 'codex'):
                    output = Path(name) / runtime / rel
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text(source if runtime == 'claude' else
                                      render(source, Path(name) / 'codex-home', policy))
                    self.assertIn(rule, output.read_text())
                    self.assertIn(measurement, output.read_text())


if __name__ == '__main__':
    unittest.main()
