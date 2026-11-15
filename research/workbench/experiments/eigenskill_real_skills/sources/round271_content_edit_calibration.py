"""One frozen cross-fixture engineering check of observed-version full-content editing."""
import json
import tempfile
from pathlib import Path

from round271_model_loop import run_instance
from round271_observed_edit_calibration_v1 import CASES, OPS, make_project
from round271_observed_edit_protocol import ContentBackend, TOOLS_CONTENT, parse_content_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest

SYSTEM = ('Use only the available functions. Read TASK.md and solution.py, run public tests, '
          'then use edit_content to replace solution.py with the corrected complete file content. '
          'The executor checks the version you observed; do not supply a revision. '
          'Read the file again after an edit, rerun public tests, and submit. One function call per turn.')
USER = 'Work on TASK.md. TASK.md is read-only; solution.py is editable.'


def make_workflow(project, hidden):
    return Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                    allowed_ops=OPS, require_failure_before_edit=True, allow_observed_edits=True)


def l0(project, hidden, case):
    wf = make_workflow(project, hidden)
    try:
        wf.call('read_file', path='TASK.md')
        seen = wf.call('read_file', path='solution.py')
        assert wf.call('run_public_tests')['exit_code'] != 0
        content = seen['content']
        for old, new in CASES[case]:
            assert old in content
            content = content.replace(old, new)
        edit = wf.call('edit_file', path='solution.py', mode='overwrite', content=content)
        observed = wf.call('read_file', path='solution.py')
        assert edit['after_sha256'] == observed['sha256'] != seen['sha256']
        assert wf.call('run_public_tests')['exit_code'] == 0
        score = wf.call('submit')
        assert score['hidden_pass'] and score['final_sha256']['solution.py'] == edit['after_sha256']
        return {'before_sha256': seen['sha256'], 'after_sha256': edit['after_sha256'],
                'hidden_pass': score['hidden_pass']}
    finally:
        wf.close()


def replay(project, hidden, result):
    wf = make_workflow(project, hidden)
    try:
        for turn in result['model_trace']:
            try:
                action = parse_content_action(turn['raw_output'])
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
    paths = {case: ROOT / 'outputs' / f'round271_content_edit_{case}_v1.json' for case in CASES}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError('frozen content-edit calibration already exists')
    references = {}
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='r271-content-ref-') as folder:
            project, hidden = make_project(Path(folder), case)
            references[case] = l0(project, hidden, case)
    backend = ContentBackend()
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='r271-content-qwen-') as folder:
            project, hidden = make_project(Path(folder), case)
            wf = make_workflow(project, hidden)
            try:
                result = run_instance(wf, backend, [dict(role='system', content=SYSTEM),
                                                    dict(role='user', content=USER)], 32768)
            finally:
                wf.close()
            result.update(case=case, model='Qwen3.5-0.8B', precision='BF16', condition='Format',
                          purpose='historical-fixture interface engineering only',
                          caveat='Old public tests reused for final acceptance; no independent hidden test.',
                          protocol='executor-observed-content-v1', reference_check=references[case],
                          initial_sha256={name: digest((project / name).read_bytes())
                                          for name in ('TASK.md', 'solution.py', 'public_tests.py')},
                          system_sha256=digest(SYSTEM.encode()), user_sha256=digest(USER.encode()),
                          tools_sha256=digest(json.dumps(TOOLS_CONTENT, sort_keys=True).encode()),
                          replay=replay(project, hidden, result))
            assert result['replay']['score_match'] and result['replay']['snapshot_match']
            paths[case].write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(json.dumps({'case': case, 'accepted_edits': result['replay']['accepted_edits'],
                              'public_tests': result['process']['public_test_calls'],
                              'final_acceptance': result['score']['hidden_pass'],
                              'vwc': result['vwc']}), flush=True)


if __name__ == '__main__':
    main()
