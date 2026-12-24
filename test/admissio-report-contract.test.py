"""Tiny instruction examples, not a production runner or filesystem sandbox."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/codex'))
from render import render


class ReportContract(unittest.TestCase):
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
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        with tempfile.TemporaryDirectory(prefix='furca-report-render-') as name:
            output = Path(name) / 'admissio.md'
            output.write_text(render(source, Path(name) / 'codex', policy))
            self.assertIn(declaration, output.read_text())


if __name__ == '__main__':
    unittest.main()
