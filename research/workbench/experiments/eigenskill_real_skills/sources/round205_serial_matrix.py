"""Continue frozen R191 matrix serially, without restarting an existing run."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from round171_real_projects import ROOT

SOURCES = Path(__file__).resolve().parent
STATE = ROOT / 'outputs/round205_serial_matrix_state.json'
FIRST = 'SmolLM2-1.7B-Instruct'
QUEUE = ['Qwen2.5-1.5B-Instruct', 'Qwen3-0.6B', 'Qwen3.5-0.8B',
         'OLMo-2-0425-1B-Instruct']


def active_runners():
    found = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            argv = (proc / 'cmdline').read_bytes().split(b'\0')
            if any(Path(a.decode()).name == 'round191_control_behavior.py'
                   for a in argv if a):
                found.append(int(proc.name))
        except (OSError, UnicodeError):
            continue
    return found


def main():
    # Exclusive creation prevents duplicate supervisors and accidental restarts.
    with STATE.open('x') as f:
        f.write('{}\n')
    hashes = {name: hashlib.sha256((SOURCES / name).read_bytes()).hexdigest()
              for name in ['round191_control_behavior.py', 'round191_audit.py',
                           'round192_control_analysis.py', 'round179_project_repair.py']}
    state = dict(pid=os.getpid(), status='starting', queue=QUEUE, completed=[],
                 frozen_source_hashes=hashes, scope='public development, not unseen evaluation')

    def save():
        STATE.write_text(json.dumps(state, indent=2) + '\n')
        print(json.dumps(state), flush=True)

    def run(script, model):
        for name, expected in hashes.items():
            assert hashlib.sha256((SOURCES / name).read_bytes()).hexdigest() == expected
        state.update(status='running', model=model, command=script)
        save()
        subprocess.run([sys.executable, str(SOURCES / script), '--model', model], check=True)

    try:
        pids = active_runners()
        assert len(pids) <= 1, ('Concurrent inference already present', pids)
        state.update(status='waiting_existing_runner', existing_pids=pids)
        save()
        while active_runners():
            time.sleep(10)
        run('round191_audit.py', FIRST)
        run('round192_control_analysis.py', FIRST)
        state['completed'].append(FIRST)
        save()
        for model in QUEUE:
            assert not active_runners(), 'Refuse concurrent inference'
            target = ROOT / ('outputs/round191_' + model + '_control_behavior.jsonl')
            assert not target.exists() and not target.with_suffix('.manifest.json').exists(), \
                'Existing output requires explicit audit; never restart implicitly'
            run('round191_control_behavior.py', model)
            run('round191_audit.py', model)
            run('round192_control_analysis.py', model)
            state['completed'].append(model)
            save()
        state.update(status='complete')
        save()
    except BaseException as exc:
        state.update(status='stopped_on_error', error=repr(exc))
        save()
        raise


if __name__ == '__main__':
    main()
