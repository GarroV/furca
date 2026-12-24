#!/usr/bin/env python3
"""Offline render/argv contract; never invokes a real SSH binary or socket."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/codex'))
from render import render


class RemoteBrief(unittest.TestCase):
    def test_rendered_open_close_arguments_and_occupied_path(self):
        source = Path(os.environ.get('FURCA_BRIEF_PATH', ROOT / 'templates/block-agent-brief.md')).read_text()
        policy = json.loads((ROOT / 'adapters/codex/models.json').read_text())
        views = {'claude': source, 'codex': render(source, Path('/synthetic/codex'), policy)}
        with tempfile.TemporaryDirectory(prefix='furca-remote-fixture-') as tmp:
            root = Path(tmp).resolve()
            scratch = root / ('long-scratch-' * 12) / "block 'quoted' space"
            scratch.mkdir(parents=True, mode=0o700)
            self.assertGreater(len(str(scratch)), 104)
            fake = root / 'ssh'
            fake.write_text('#!' + sys.executable + '\nimport json,os,sys\n'
                            'with open(os.environ["ARGV_LOG"], "a") as f:\n'
                            ' f.write(json.dumps([os.getcwd(),sys.argv[1:]])+"\\n")\n')
            fake.chmod(0o700)
            log = root / 'argv.jsonl'
            env = dict(os.environ, PATH=str(root), ARGV_LOG=str(log))
            host = "fixture host'quoted"
            for runtime, text in views.items():
                with self.subTest(runtime=runtime):
                    self.assertIn('blocked secret-transfer: adapter gap', text)
                    self.assertIn('Never rename a file, pipe its contents', text)
                    self.assertIn('Keep existing SSH host-key and authentication verification', text)
                    self.assertIn('never unlink a socket', text)
                    self.assertNotIn('/tunnel.sock', text)
                    commands = []
                    for action in ('open', 'close'):
                        command = re.search(r'<!-- tunnel-' + action + r' -->\n```sh\n(.*?)\n```', text, re.S).group(1)
                        for key, value in {'scratch directory shell argument': shlex.quote(str(scratch)),
                                           'stand host shell argument': shlex.quote(host),
                                           'forward port': '43127'}.items():
                            command = command.replace('{{' + key + '}}', value)
                        self.assertNotIn('{{', command)
                        commands.append(command)
                    log.unlink(missing_ok=True)
                    for command in commands:
                        subprocess.run(['/bin/sh', '-c', command], env=env, check=True)
                    records = [json.loads(line) for line in log.read_text().splitlines()]
                    self.assertEqual(records, [[str(scratch), ['-f', '-N', '-M', '-o', 'ControlPersist=no',
                        '-o', 'ExitOnForwardFailure=yes', '-S', './t.sock', '-L',
                        '127.0.0.1:43127:127.0.0.1:43127', host]],
                        [str(scratch), ['-S', './t.sock', '-O', 'exit', host]]])
                    # A file or dangling link must block opening without deletion or SSH.
                    entry = scratch / 't.sock'
                    for kind in ('file', 'symlink'):
                        if kind == 'file':
                            entry.write_text('foreign fixture')
                        else:
                            entry.symlink_to(root / 'missing-target')
                        result = subprocess.run(['/bin/sh', '-c', commands[0]], env=env)
                        self.assertNotEqual(result.returncode, 0)
                        self.assertTrue(entry.exists() or entry.is_symlink())
                        self.assertEqual(len(log.read_text().splitlines()), 2)
                        entry.unlink()


if __name__ == '__main__':
    unittest.main()
