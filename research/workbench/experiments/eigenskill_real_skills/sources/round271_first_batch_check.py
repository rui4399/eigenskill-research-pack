"""Isolated engineering checks for the first cross-domain author fixtures."""
import json
import tempfile
from pathlib import Path

from round271_workflow_engine import Workflow, digest, verified_workflow_completion

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/round271_development_projects'
HIDDEN = ROOT / 'data/round271_hidden_checks'
OPS = {'read_file', 'run_public_tests', 'run_candidate_tests', 'edit_file', 'submit'}


def variant_check(case, name):
    fixture = DATA / case
    with tempfile.TemporaryDirectory(prefix='r271-batch-') as tmp:
        project = Path(tmp)
        for filename in ('TASK.md', 'public_tests.py'):
            (project / filename).write_bytes((fixture / filename).read_bytes())
        (project / 'solution.py').write_bytes((fixture / name).read_bytes())
        wf = Workflow(project, HIDDEN / case / 'tests.py', ['TASK.md', 'solution.py'], ['solution.py'],
                      allowed_ops=OPS)
        try:
            public = wf.call('run_public_tests')
            score = wf.call('submit')
            return {'public_exit': public['exit_code'], 'hidden_pass': score['hidden_pass'],
                    'hidden_exit': score['exit_code']}
        finally:
            wf.close()


def reference_trace(case):
    fixture = DATA / case
    tdd = case in ('R271-17', 'R271-18')
    writable = ['solution.py', 'candidate_tests.py'] if tdd else ['solution.py']
    wf = Workflow(fixture, HIDDEN / case / 'tests.py', ['TASK.md', 'solution.py'], writable,
                  domain='tdd' if tdd else 'debugging', allowed_ops=OPS,
                  require_failure_before_edit=not tdd)
    try:
        wf.call('read_file', path='TASK.md')
        source = wf.call('read_file', path='solution.py')
        public_before = wf.call('run_public_tests')
        assert public_before['exit_code'] != 0
        if tdd:
            test = ('import importlib.util\nfrom pathlib import Path\n'
                    'spec=importlib.util.spec_from_file_location("solution",Path("/work/solution.py"))\n'
                    'solution=importlib.util.module_from_spec(spec)\nspec.loader.exec_module(solution)\n')
            test += ("assert solution.unique_slugs(['A', 'a']) == ['a', 'a-2']\n" if case == 'R271-17'
                     else 'assert solution.merge_intervals([(1,2),(2,3)]) == [(1,2),(2,3)]\n')
            created = wf.call('edit_file', path='candidate_tests.py', mode='create',
                              expected_sha256=None, content=test)
            red = wf.call('run_candidate_tests')
            assert red['exit_code'] != 0 and 'AssertionError' in red['stderr']
        reference = (fixture / 'reference_solution.py').read_text(encoding='utf-8')
        edit = wf.call('edit_file', path='solution.py', mode='replace', expected_sha256=source['sha256'],
                       old=source['content'], new=reference)
        current = wf.call('read_file', path='solution.py')
        assert current['sha256'] == edit['after_sha256'] != source['sha256']
        if tdd:
            green = wf.call('run_candidate_tests')
            assert green['exit_code'] == 0
        public_after = wf.call('run_public_tests')
        score = wf.call('submit')
        assert public_after['exit_code'] == 0 and score['hidden_pass']
        assert verified_workflow_completion(wf.domain, score, wf.log)
        return {'steps': [event['op'] for event in wf.log], 'before_sha256': source['sha256'],
                'after_sha256': edit['after_sha256'], 'final_sha256': score['final_sha256']['solution.py'],
                'candidate_test_sha256': created['after_sha256'] if tdd else None,
                'hidden_pass': score['hidden_pass'], 'vwc': True}
    finally:
        wf.close()


def main():
    report = {'evidence_level': 'scripted engineering checks; author fixtures unreviewed',
              'model_generations': 0, 'skill_conditions': 0, 'cases': {}}
    for case in ('R271-04', 'R271-17', 'R271-18'):
        variants = {name: variant_check(case, name) for name in ('solution.py', 'reference_solution.py', 'mutant_solution.py')}
        assert not variants['solution.py']['hidden_pass'] and not variants['mutant_solution.py']['hidden_pass']
        assert variants['reference_solution.py']['hidden_pass']
        trace = reference_trace(case)
        report['cases'][case] = {'variants': variants, 'reference_trace': trace,
                                 'input_sha256': {name: digest((DATA / case / name).read_bytes()) for name in
                                                  ('TASK.md', 'solution.py', 'public_tests.py',
                                                   'reference_solution.py', 'mutant_solution.py')},
                                 'hidden_sha256': digest((HIDDEN / case / 'tests.py').read_bytes())}
    out = ROOT / 'outputs/round271_first_batch_non_mcp_v1.json'
    if out.exists():
        raise FileExistsError(out)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({case: row['variants'] for case, row in report['cases'].items()}))


if __name__ == '__main__':
    main()
