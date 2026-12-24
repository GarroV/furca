#!/usr/bin/env python3
"""Disposable repo proves explicit commits preserve another staged entry."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    project = home / 'repo'
    project.mkdir()
    env = dict(PATH=os.environ['PATH'], HOME=tmp, GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE='1',
               GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
               GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid')

    def git(*args):
        return subprocess.check_output(['git', '-C', str(project), *args], env=env)

    def guard(command):
        event = dict(tool_name='Bash', cwd=str(project),
                     tool_input=dict(command=command))
        result = subprocess.run([sys.executable, str(ROOT / 'hooks/guard-commit-scope.py')],
                                input=json.dumps(event), text=True, capture_output=True,
                                env=env, check=True)
        return json.loads(result.stdout or '{}').get('hookSpecificOutput', {})

    git('init', '-q')
    for name in ('A', 'B'):
        (project / name).write_text('original\n')
    git('add', '--', 'A', 'B')
    git('-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'fixture')
    subprocess.run([sys.executable, str(ROOT / 'hooks/keep-building.py'),
                    '--start', str(project), 'fixture-session'], env=env,
                   check=True, capture_output=True)
    (project / 'B').write_text('foreign staged\n')
    git('add', '--chmod=+x', '--', 'B')
    entry = git('ls-files', '--stage', '--', 'B')
    diff = git('diff', '--cached', '--binary', '--', 'B')
    (project / 'A').write_text('owned\n')
    compound = "git add A && git commit -qm owned"
    if '--baseline' in sys.argv:
        decision = guard(compound)
        assert decision.get('permissionDecision') == 'allow', decision
        assert 'B' in decision.get('additionalContext', '')
        subprocess.run(['sh', '-c', compound], cwd=project, env=env, check=True)
        assert git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD').splitlines() == [b'A', b'B']
        print('BASELINE: warning permits compound; actual commit contains A and B')
        sys.exit(0)
    for command in (compound, 'git commit -m owned', 'git commit --amend --no-edit',
                    'git commit --include -m owned -- A', 'git commit --amend -m owned -- A',
                    'git commit -m owned --', 'git commit -m owned -- :/',
                    'git commit -m owned -- "*.py"', 'git commit --pathspec-from-file=paths',
                    'git commit -m owned -- "$TARGET"'):
        assert guard(command).get('permissionDecision') == 'deny', command
        assert git('ls-files', '--stage', '--', 'B') == entry
    for command in ('git status', 'echo "git commit -m inert"',
                    'git add A', 'git commit -m owned -- A',
                    'git add A && git commit --only -m owned -- A'):
        assert guard(command).get('permissionDecision') != 'deny', command
    command = 'git add A && git commit --only -qm owned -- A'
    assert guard(command).get('permissionDecision') != 'deny'
    subprocess.run(['sh', '-c', command], cwd=project, env=env, check=True)
    assert git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD').splitlines() == [b'A']
    assert git('ls-files', '--stage', '--', 'B') == entry
    assert git('diff', '--cached', '--binary', '--', 'B') == diff
print('PASS commit scope refusal, explicit A commit and unchanged staged B blob/mode/diff')
