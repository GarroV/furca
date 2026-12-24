#!/usr/bin/env python3
"""Offline CLI ownership checks; no ambient client or Git configuration."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp)
    project = home / 'project'
    project.mkdir()
    env = dict(PATH=os.environ['PATH'], HOME=tmp, CODEX_HOME=str(home / 'codex'),
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               PYTHONDONTWRITEBYTECODE='1')

    def run(script, mode, *identity, extra=None):
        return subprocess.run([sys.executable, str(ROOT / script), mode, str(project),
                               *identity], env=dict(env, **(extra or {})),
                              capture_output=True, text=True)

    shared = 'hooks/keep-building.py'
    path = Path(run(shared, '--marker-path').stdout.strip())
    assert run(shared, '--start', 'A').returncode == 0
    original = path.read_bytes()
    if '--baseline' in sys.argv:
        assert run(shared, '--start', 'B').returncode == 0
        assert json.loads(path.read_text())['session_id'] == 'B'
        assert run(shared, '--stop', 'A').returncode == 0 and not path.exists()
        print('BASELINE: B overwrites A; A removes B marker')
        sys.exit(0)
    for mode in ('--start', '--stop'):
        for identity, extra in [(('B',), {}), ((), {}),
                                (('A',), {'CLAUDE_CODE_SESSION_ID': 'B'})]:
            result = run(shared, mode, *identity, extra=extra)
            assert result.returncode != 0 and 'A' in result.stderr, result
            assert path.read_bytes() == original
    assert run(shared, '--start', 'A').returncode == 0
    assert run(shared, '--stop', extra={'CLAUDE_CODE_SESSION_ID': 'A'}).returncode == 0
    assert not path.exists()
    assert run(shared, '--stop').returncode == 0
    for _ in range(4):
        starts = [subprocess.Popen([sys.executable, str(ROOT / shared), '--start',
                                   str(project), owner], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                  for owner in ('A', 'B')]
        results = [p.communicate() for p in starts]
        assert sorted(p.returncode for p in starts) == [0, 1], results
        owner = json.loads(path.read_text())['session_id']
        assert owner in ('A', 'B')
        assert run(shared, '--stop', owner).returncode == 0
    adapter = 'adapters/codex/continuity.py'
    cpath = Path(run(adapter, '--marker-path').stdout.strip())
    codex = {'CODEX_THREAD_ID': 'C', 'CLAUDE_CODE_SESSION_ID': 'other-runtime'}
    assert run(adapter, '--start', extra=codex).returncode == 0
    original = cpath.read_bytes()
    for mode in ('--start', '--stop'):
        assert run(adapter, mode, extra={'CODEX_THREAD_ID': 'D'}).returncode != 0
        assert run(adapter, mode, 'C', extra={'CODEX_THREAD_ID': 'D'}).returncode != 0
        assert run(adapter, mode).returncode != 0
        assert cpath.read_bytes() == original
    assert run(adapter, '--stop', extra=codex).returncode == 0
    assert run(adapter, '--stop').returncode == 0
    assert not cpath.exists() and not path.exists()
    # Existing ownerless schema remains supported.
    assert run(shared, '--start').returncode == 0
    assert json.loads(path.read_text())['session_id'] is None
    assert run(shared, '--stop').returncode == 0
print('PASS marker ownership, identity isolation, resume, absent stop and concurrent starts')
