"""Frozen two-fixture engineering calibration for executor-held observed versions."""
import json
import tempfile
from pathlib import Path

from round271_model_loop import run_instance
from round271_observed_edit_protocol import Backend, TOOLS, parse_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest

CASES = {
    'retry-budget': [('for i in range(max_attempts + 1):', 'for i in range(max_attempts):'),
                     ('if i == max_attempts:', 'if i == max_attempts - 1:')],
    'tenant-cache': [('return resource', 'return tenant, resource')],
}
OPS = {'read_file', 'run_public_tests', 'edit_file', 'submit'}
SYSTEM = ('Use only the available functions. Read TASK.md and solution.py, run public tests, '
          'then make a short exact replacement in solution.py. The executor checks the file version '
          'you observed when reading; do not supply a revision. After editing, rerun public tests '
          'and submit. Call one function per turn.')
USER = 'Work on TASK.md. TASK.md is read-only; solution.py is editable.'


def make_project(folder, case):
    old = ROOT / 'data/round171_real_projects' / case
    project = folder / 'project'
    project.mkdir()
    for source, dest in [('TASK.md', 'TASK.md'), ('solution.py', 'solution.py'), ('tests.py', 'public_tests.py')]:
        (project / dest).write_bytes((old / source).read_bytes())
    hidden = folder / 'hidden.py'
    hidden.write_bytes((old / 'tests.py').read_bytes())
    return project, hidden


def reference_check(project, hidden, case):
    old, new = CASES[case][0]
    wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                  allowed_ops=OPS | {'write_file'}, allow_observed_edits=True)
    try:
        original = wf.call('read_file', path='solution.py')
        pre = wf.call('run_public_tests')
        assert pre['exit_code'] != 0, (case, pre)
        # An internal competing change invalidates the version observed by the model.
        wf.call('write_file', path='solution.py', content=original['content'] + '\n')
        before = (wf.work / 'solution.py').read_bytes()
        try:
            wf.call('edit_file', path='solution.py', mode='replace', old=old, new=new)
        except ValueError as exc:
            assert str(exc) == 'STALE_REVISION'
        else:
            raise AssertionError('stale edit accepted')
        assert (wf.work / 'solution.py').read_bytes() == before
    finally:
        wf.close()
    wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                  allowed_ops=OPS, require_failure_before_edit=True, allow_observed_edits=True)
    try:
        wf.call('read_file', path='TASK.md')
        initial = wf.call('read_file', path='solution.py')
        pre = wf.call('run_public_tests')
        for index, (old, new) in enumerate(CASES[case]):
            if index:
                wf.call('read_file', path='solution.py')
                assert wf.call('run_public_tests')['exit_code'] != 0
            edit = wf.call('edit_file', path='solution.py', mode='replace', old=old, new=new)
        current = wf.call('read_file', path='solution.py')
        post = wf.call('run_public_tests')
        score = wf.call('submit')
        assert pre['exit_code'] != 0 and edit['version_guard'] == 'observed_sha256'
        assert current['sha256'] == edit['after_sha256'] != initial['sha256']
        assert post['exit_code'] == 0 and score['hidden_pass']
        return {'old_sha256': initial['sha256'], 'new_sha256': current['sha256'],
                'pre_exit': pre['exit_code'], 'post_exit': post['exit_code'],
                'final_acceptance': score['hidden_pass'], 'stale_guard_test': 'passed'}
    finally:
        wf.close()


def replay(project, hidden, result):
    wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                  allowed_ops=OPS, require_failure_before_edit=True, allow_observed_edits=True)
    try:
        for turn in result['model_trace']:
            try:
                action = parse_action(turn['raw_output'])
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
    output_dir = ROOT / 'outputs'
    paths = {case: output_dir / f'round271_observed_edit_{case}_v1.json' for case in CASES}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError('frozen calibration output already exists')
    # Reference checks precede model loading and cannot change the tool or prompt per case.
    references = {}
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='r271-observed-reference-') as folder:
            project, hidden = make_project(Path(folder), case)
            references[case] = reference_check(project, hidden, case)
    backend = Backend()
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='r271-observed-qwen-') as folder:
            project, hidden = make_project(Path(folder), case)
            manifest = {name: digest((project / name).read_bytes()) for name in ('TASK.md', 'solution.py', 'public_tests.py')}
            wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                          allowed_ops=OPS, require_failure_before_edit=True, allow_observed_edits=True)
            try:
                result = run_instance(wf, backend, [dict(role='system', content=SYSTEM),
                                                    dict(role='user', content=USER)], 32768)
            finally:
                wf.close()
            result.update(case=case, model='Qwen3.5-0.8B', precision='BF16', condition='Format',
                          purpose='engineering calibration only', protocol='observed-edit-v1',
                          caveat='Old public test reused for final acceptance; no independent hidden test.',
                          initial_sha256=manifest, reference_check=references[case],
                          system_sha256=digest(SYSTEM.encode()), user_sha256=digest(USER.encode()),
                          tools_sha256=digest(json.dumps(TOOLS, sort_keys=True).encode()),
                          replay=replay(project, hidden, result))
            assert result['replay']['score_match'] and result['replay']['snapshot_match']
            paths[case].write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(json.dumps({'case': case, 'decisions': result['decisions'], 'termination': result['termination'],
                              'accepted_edits': result['replay']['accepted_edits'],
                              'final_acceptance': result['score']['hidden_pass'], 'vwc': result['vwc']}), flush=True)


if __name__ == '__main__':
    main()
