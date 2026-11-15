"""Workflow bridge to real stdio checks for the R271 first MCP batch."""
import json
import subprocess
from pathlib import Path

EVALUATOR = Path(__file__).with_name('round271_mcp_batch_evaluate.py')
PYTHON = '/home/rui/.venvs/eigenskill-r271-mcp/bin/python'


def check(project, phase, manifest):
    try:
        proc = subprocess.run([PYTHON, str(EVALUATOR), str(project), phase, str(manifest)],
                              capture_output=True, text=True, timeout=25)
        if proc.returncode:
            raise RuntimeError(proc.stderr[-500:])
        result = json.loads(proc.stdout)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        result = {'passed': False, 'checks': {}, 'trace': [],
                  'error': type(exc).__name__ + ': ' + str(exc)[:500]}
    return {'exit_code': 0 if result['passed'] else 1, 'timeout': False,
            'stdout': json.dumps({'checks': result['checks'], 'trace': result['trace']}, ensure_ascii=False),
            'stderr': result.get('error', ''), 'checks': result['checks'],
            'mcp_pass': result['passed'], 'real_stdio': True, 'sandbox': True}
