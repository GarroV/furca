"""One isolated install and consumer-argument proof for the existing helper."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PackageHelper(unittest.TestCase):
    def test_installed_package_validates_consumer_and_tracks_drift(self):
        with tempfile.TemporaryDirectory(prefix='furca-package-install-') as name:
            home = Path(name).resolve()
            codex = home/'codex'
            env = dict(os.environ, HOME=str(home), CODEX_HOME=str(codex),
                       PYTHONDONTWRITEBYTECODE='1')
            def install(*args):
                return subprocess.run(['python3', str(ROOT/'adapters/codex/install.py'), *args],
                                      env=env, capture_output=True, text=True)
            result = install()
            self.assertEqual(result.returncode, 0, result.stderr)
            bundle = codex/'furca/runtime'
            helper = bundle/'test/package.test.sh'
            self.assertTrue(helper.is_file(), 'missing runtime package helper')
            self.assertEqual(stat.S_IMODE(helper.stat().st_mode), 0o755)
            manifest = json.loads((codex/'furca/installation.json').read_text())
            digest = lambda data: hashlib.sha256(data).hexdigest()
            self.assertEqual(manifest['inputs']['test/package.test.sh'],
                             digest((ROOT/'test/package.test.sh').read_bytes()))
            self.assertEqual(manifest['outputs'][str(helper)], digest(helper.read_bytes()))
            dependency = bundle/'templates/state/check-requirement-coverage.py'
            self.assertTrue(dependency.is_file())
            self.assertEqual(manifest['outputs'][str(dependency)], digest(dependency.read_bytes()))
            project = home/'synthetic consumer'
            docs = project/'docs/furca'
            (docs/'blocks').mkdir(parents=True)
            (docs/'blocks/late.md').write_text('# Block\n## API contract\nSynthetic.\n'
                '## Definition of Done for the block\nSynthetic check.\n')
            (docs/'spec.md').write_text('# Spec\n## Scope\nSynthetic.\n')
            (docs/'plan.md').write_text('# Plan\n## Blocks\nNo registration yet.\n')
            (project/'tasks.md').write_text('| T001 | late | — | todo | Synthetic | — | 1 |\n')
            def validate():
                return subprocess.run(['bash',str(helper),str(project)], env=env,
                                      capture_output=True,text=True)
            invalid = validate()
            self.assertNotEqual(invalid.returncode, 0)
            self.assertIn('late', invalid.stdout)
            (docs/'plan.md').write_text('# Plan\n## Blocks\nlate\n')
            valid = validate()
            self.assertEqual(valid.returncode, 0, valid.stdout+valid.stderr)
            self.assertEqual(install('--check').returncode, 0)
            saved = helper.read_bytes()
            helper.write_bytes(saved+b'\n# synthetic drift\n')
            self.assertNotEqual(install('--check').returncode, 0)
            helper.write_bytes(saved)
            print('isolated installed package: incomplete consumer rejected, valid accepted; '
                  'dependency closure/manifest/hash/mode current; helper drift rejected')


if __name__ == '__main__':
    unittest.main()
