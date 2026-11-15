"""One general line-edit interface calibration across two historical fixtures."""
import json
import tempfile
from pathlib import Path

from round271_model_loop import run_instance
from round271_observed_edit_calibration_v1 import CASES, OPS, make_project
from round271_observed_edit_protocol import LineBackend, TOOLS_LINE, parse_line_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest

LINES = {'retry-budget': [(2, '    for i in range(max_attempts):'),
                          (6, '            if i == max_attempts - 1:')],
         'tenant-cache': [(2, '    return tenant, resource')]}
SYSTEM = ('Use the available functions. Read TASK.md and solution.py. Replace the incorrect source '
          'line using edit_line with path, one-based line_number and the complete new line. The executor '
          'checks the version you observed; do not supply a revision. Reread after any edit before another '
          'edit. Run public tests on the current workspace and submit. One function call per turn.')
USER = 'Work on TASK.md. TASK.md is read-only; solution.py is editable.'


def reference(project, hidden, case):
    wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                  allowed_ops=OPS, allow_observed_edits=True)
    try:
        before = wf.call('read_file', path='solution.py')
        assert wf.call('run_public_tests')['exit_code'] != 0
        for number, text in LINES[case]:
            wf.call('read_file', path='solution.py')
            wf.call('edit_file', path='solution.py', mode='line', line_number=number, new=text)
        current = wf.call('read_file', path='solution.py')
        post = wf.call('run_public_tests')
        score = wf.call('submit')
        assert post['exit_code'] == 0 and score['hidden_pass']
        return {'before_sha256': before['sha256'], 'after_sha256': current['sha256'],
                'hidden_pass': score['hidden_pass']}
    finally:
        wf.close()


def replay(project, hidden, result):
    wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                  allowed_ops=OPS, allow_observed_edits=True)
    try:
        for step in result['model_trace']:
            try:
                action = parse_line_action(step['raw_output'])
                wf.call(action['op'], **action['args'])
            except (ValueError, KeyError, AssertionError, TypeError):
                pass
        score = wf.log[-1]['result'] if wf.closed else wf.timeout_submit()
        snapshot = {name: (wf.work / name).read_text(encoding='utf-8') if (wf.work / name).exists() else None
                    for name in sorted(wf.readable | wf.writable)}
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code', 'final_sha256',
                'hidden_stdout_sha256', 'hidden_stderr_sha256')
        return {'score_match': all(score[key] == result['score'][key] for key in keys),
                'snapshot_match': snapshot == result['final_snapshot'],
                'accepted_edits': sum(row['op'] == 'edit_file' and 'result' in row for row in wf.log)}
    finally:
        wf.close()


def main():
    paths = {case: ROOT / 'outputs' / f'round271_observed_line_{case}_v1.json' for case in LINES}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError('calibration already ran')
    refs = {}
    for case in LINES:
        with tempfile.TemporaryDirectory(prefix='r271-line-ref-') as folder:
            project, hidden = make_project(Path(folder), case)
            refs[case] = reference(project, hidden, case)
    backend = LineBackend()
    for case in LINES:
        with tempfile.TemporaryDirectory(prefix='r271-line-qwen-') as folder:
            project, hidden = make_project(Path(folder), case)
            wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                          allowed_ops=OPS, allow_observed_edits=True)
            try:
                result = run_instance(wf, backend, [dict(role='system', content=SYSTEM),
                                                    dict(role='user', content=USER)], 32768)
            finally:
                wf.close()
            result.update(case=case, model='Qwen3.5-0.8B', precision='BF16', condition='Format',
                          purpose='historical-fixture interface engineering only',
                          caveat='Old public test reused for final acceptance; no independent hidden test.',
                          protocol='executor-observed-line-v1', reference_check=refs[case],
                          initial_sha256={name: digest((project / name).read_bytes()) for name in
                                          ('TASK.md', 'solution.py', 'public_tests.py')},
                          system_sha256=digest(SYSTEM.encode()), user_sha256=digest(USER.encode()),
                          tools_sha256=digest(json.dumps(TOOLS_LINE, sort_keys=True).encode()),
                          replay=replay(project, hidden, result))
            assert result['replay']['score_match'] and result['replay']['snapshot_match']
            paths[case].write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(json.dumps({'case': case, 'decisions': result['decisions'],
                              'accepted_edits': result['replay']['accepted_edits'],
                              'final_acceptance': result['score']['hidden_pass'],
                              'vwc': result['vwc']}), flush=True)


if __name__ == '__main__':
    main()
