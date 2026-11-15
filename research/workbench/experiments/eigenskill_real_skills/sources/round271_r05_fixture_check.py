"""Scripted R271-05 fixture acceptance; no model generation or Skill comparison."""
import hashlib
import json
from pathlib import Path

from round271_workflow_engine import Workflow, digest, verified_workflow_completion

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'data/round271_development_projects/R271-05'
HIDDEN = ROOT / 'data/round271_hidden_checks/R271-05/tests.py'
OPS = {'read_file', 'run_public_tests', 'edit_file', 'submit'}


def check():
    original = (FIXTURE / 'solution.py').read_text(encoding='utf-8')
    reference = (FIXTURE / 'reference_solution.py').read_text(encoding='utf-8')
    mutant_paths = ['mutant_solution.py', 'mutant_swallow_error.py', 'mutant_skip_tail.py',
                    'mutant_double_ack.py', 'mutant_hardcode.py']
    mutants = [(name.removesuffix('.py'), (FIXTURE / name).read_text(encoding='utf-8'))
               for name in mutant_paths]
    outcomes = {}
    for variant, source in [('buggy', original), ('reference', reference), *mutants]:
        with __import__('tempfile').TemporaryDirectory(prefix='r271-r05-') as tmp:
            workspace = Path(tmp)
            for name in ('TASK.md', 'public_tests.py'):
                (workspace / name).write_bytes((FIXTURE / name).read_bytes())
            (workspace / 'solution.py').write_text(source, encoding='utf-8')
            wf = Workflow(workspace, HIDDEN, ['TASK.md', 'solution.py'], ['solution.py'], allowed_ops=OPS)
            try:
                public = wf.call('run_public_tests')
                hidden = wf.call('submit')
                outcomes[variant] = {'public_exit_code': public['exit_code'], 'public_timeout': public['timeout'],
                                     'hidden_pass': hidden['hidden_pass'], 'hidden_exit_code': hidden['exit_code']}
            finally:
                wf.close()
    assert outcomes['buggy']['public_exit_code'] != 0 and not outcomes['buggy']['hidden_pass']
    assert all(not outcomes[name]['hidden_pass'] for name, _ in mutants)
    assert outcomes['reference']['public_exit_code'] == 0 and outcomes['reference']['hidden_pass']

    wf = Workflow(FIXTURE, HIDDEN, ['TASK.md', 'solution.py'], ['solution.py'], allowed_ops=OPS,
                  require_failure_before_edit=True)
    try:
        wf.call('read_file', path='TASK.md')
        initial = wf.call('read_file', path='solution.py')
        pre = wf.call('run_public_tests')
        assert pre['exit_code'] != 0
        edit = wf.call('edit_file', path='solution.py', mode='replace', expected_sha256=initial['sha256'],
                       old="        acknowledge(task['id'])\n        results.append(persist(task))",
                       new="        result = persist(task)\n        acknowledge(task['id'])\n        results.append(result)")
        after = wf.call('read_file', path='solution.py')
        assert after['sha256'] == edit['after_sha256'] and after['sha256'] != initial['sha256']
        post = wf.call('run_public_tests')
        score = wf.call('submit')
        assert post['exit_code'] == 0 and score['hidden_pass']
        assert verified_workflow_completion('debugging', score, wf.log)
        trace = {'pre_public_exit_code': pre['exit_code'], 'post_public_exit_code': post['exit_code'],
                 'before_sha256': initial['sha256'], 'after_sha256': after['sha256'],
                 'final_sha256': score['final_sha256']['solution.py'], 'hidden_pass': score['hidden_pass'],
                 'vwc': True, 'steps': [row['op'] for row in wf.log]}
    finally:
        wf.close()
    return {'scenario_id': 'R271-05', 'evidence_level': 'scripted fixture engineering only',
            'model_generations': 0, 'skill_conditions': 0,
            'input_sha256': {str(path.relative_to(ROOT)).replace('\\', '/'): digest(path.read_bytes())
                             for path in [*(FIXTURE / name for name in ('TASK.md', 'solution.py', 'public_tests.py',
                                                                       'reference_solution.py', *mutant_paths)), HIDDEN]},
            'variants': outcomes, 'reference_trace': trace}


if __name__ == '__main__':
    result = check()
    output = ROOT / 'outputs/round271_r05_fixture_check_v2.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'variants': result['variants'], 'reference_trace': result['reference_trace']}))
