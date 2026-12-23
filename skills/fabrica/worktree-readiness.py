#!/usr/bin/env python3
"""Execute the project's explicit locked setup and bounded check before dispatch."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def run(argv, root, timeout):
    result = {'started': False, 'exitCode': None}
    try:
        with subprocess.Popen(argv, cwd=root, start_new_session=True,
                              stdout=sys.stderr, stderr=sys.stderr) as process:
            result['started'] = True
            try:
                result['exitCode'] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                result['timedOut'] = True
    except OSError as error:
        result['error'] = str(error)
    return result


def prepare(root):
    root = Path(root).resolve()
    if Path(git(root, 'rev-parse', '--show-toplevel')).resolve() != root:
        raise ValueError('project must be the worktree root')
    receipt_path = Path(git(root, 'rev-parse', '--absolute-git-dir')) / 'furca-readiness.json'
    receipt = {'ready': False, 'root': str(root), 'head': git(root, 'rev-parse', 'HEAD'),
               'time': time.time(), 'bootstrap': {'started': False}, 'check': {'started': False}}
    try:
        contract_path = root / '.furca/worktree-setup.json'
        raw = contract_path.read_bytes()
        receipt['contractHash'] = hashlib.sha256(raw).hexdigest()
        config = json.loads(raw)
        timeout = config['timeoutSeconds']
        if type(timeout) is not int or not 1 <= timeout <= 480:
            raise ValueError('timeoutSeconds must be 1..480 per command')
        for key in ('bootstrap', 'check'):
            if not isinstance(config[key], list) or not config[key] or not all(
                    isinstance(arg, str) and arg for arg in config[key]):
                raise ValueError(key + ' must be nonempty argv')
        locks = config['lockfiles']
        if not isinstance(locks, list) or not locks:
            raise ValueError('explicit lockfiles required')
        def hashes():
            values = {}
            for name in locks:
                path = (root / name).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValueError('lockfile missing or outside worktree')
                git(root, 'ls-files', '--error-unmatch', '--', name)
                values[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            return values
        receipt['lockfiles'] = hashes()
        # Inspect before setup too: prepare scripts must not replace a foreign hook.
        def hooks(activate=False):
            hookdir = root / '.githooks'
            current = subprocess.run(['git', '-C', str(root), 'config', '--get',
                                      'core.hooksPath'], capture_output=True, text=True)
            value = current.stdout.strip()
            if current.returncode not in (0, 1):
                raise ValueError('cannot read effective hooksPath')
            # Relative .githooks follows each worktree; absolute main-copy paths do not.
            if current.returncode == 0 and value != '.githooks':
                raise ValueError('foreign hooksPath: preserved; explicit composition required')
            local = subprocess.run(['git', '-C', str(root), 'config', '--local',
                                    '--get', 'core.hooksPath'], capture_output=True, text=True)
            if local.returncode not in (0, 1) or (local.returncode == 0 and local.stdout.strip() != '.githooks'):
                raise ValueError('foreign or unreadable local hooksPath: preserved')
            if not hookdir.is_dir():
                return 'absent'
            if activate:
                if local.returncode == 1:
                    subprocess.run(['git', '-C', str(root), 'config', '--local',
                                    'core.hooksPath', '.githooks'], check=True)
                if git(root, 'config', '--get', 'core.hooksPath') != '.githooks':
                    raise ValueError('local hooksPath inactive')
                if git(root, 'config', '--local', '--get', 'core.hooksPath') != '.githooks':
                    raise ValueError('local hooksPath missing')
                if not os.access(hookdir / 'pre-push', os.X_OK):
                    raise ValueError('pre-push missing or not executable')
            return 'active' if activate else 'pending'
        hooks()
        receipt['bootstrap'] = run(config['bootstrap'], root, timeout)
        if receipt['bootstrap'].get('exitCode') != 0:
            raise ValueError('locked bootstrap failed; check not run')
        if hashes() != receipt['lockfiles'] or contract_path.read_bytes() != raw:
            raise ValueError('bootstrap changed lockfiles or setup contract')
        receipt['hooks'] = hooks(activate=True)
        receipt['check'] = run(config['check'], root, timeout)
        if receipt['check'].get('exitCode') != 0:
            raise ValueError('bounded check failed or could not start')
        if hashes() != receipt['lockfiles'] or contract_path.read_bytes() != raw:
            raise ValueError('check changed lockfiles or setup contract')
        hooks(activate=True)
        receipt['ready'] = True
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        receipt['error'] = str(error)
    # Git-dir receipt belongs to this worktree and overwrites stale success on failure.
    temporary = receipt_path.with_suffix('.tmp')
    temporary.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(receipt_path)
    print(json.dumps({'ready': receipt['ready'], 'receipt': str(receipt_path),
                      'error': receipt.get('error')}))
    return 0 if receipt['ready'] else 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: worktree-readiness.py PROJECT_ROOT')
    sys.exit(prepare(sys.argv[1]))
