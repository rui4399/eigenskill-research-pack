"""Synchronous bridge from the model workflow to the isolated stdio evaluator."""
import json
import subprocess
from pathlib import Path

EVALUATOR = Path(__file__).with_name('round271_mcp_evaluate.py')
PYTHON = '/home/rui/.venvs/eigenskill-r271-mcp/bin/python'


def check_mcp(project, phase, hidden_manifest):
    try:
        completed = subprocess.run([PYTHON, str(EVALUATOR), str(project), phase, str(hidden_manifest)],
                                   capture_output=True, text=True, timeout=25)
        if completed.returncode:
            raise RuntimeError(f'evaluator exit {completed.returncode}: {completed.stderr[-600:]}')
        report = json.loads(completed.stdout)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        report = {'passed': False, 'phase': phase, 'checks': {}, 'trace': [],
                  'error': type(exc).__name__ + ': ' + str(exc)[:600]}
    return {'exit_code': 0 if report['passed'] else 1, 'timeout': False,
            'stdout': json.dumps({'checks': report['checks'], 'trace': report['trace']}, ensure_ascii=False),
            'stderr': report.get('error', ''), 'checks': report['checks'],
            'mcp_pass': report['passed'], 'real_stdio': True, 'sandbox': True}
