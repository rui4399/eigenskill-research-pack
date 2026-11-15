"""Structured verdict engineering checks on two unreviewed development scenarios."""
import json
from pathlib import Path

from round271_workflow_engine import Workflow, digest, verified_workflow_completion

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/round271_development_projects'
HIDDEN = ROOT / 'data/round271_hidden_checks'
OPS = {'read_file', 'run_public_tests', 'submit'}


def run(case, key, checks, plan):
    fixture = DATA / case
    hidden = HIDDEN / case / 'tests.py'
    wf = Workflow(fixture, hidden, ['TASK.md', 'solution.py'], [], domain='verification',
                  verification_key=key, verification_checks=checks, allowed_ops=OPS)
    try:
        wf.call('read_file', path='TASK.md')
        wf.call('read_file', path='solution.py')
        observed = {name: wf.call('run_public_tests', check=name) for name in checks}
        claims = plan(wf, observed)
        score = wf.call('submit', claims=claims)
        return {'public': {name: {'exit_code': row['exit_code'], 'revision': row['revision']}
                           for name, row in observed.items()},
                'claims': claims, 'hidden_pass': score['hidden_pass'],
                'hidden_function_pass': score['hidden_function_pass'],
                'artifact': score['artifact'],
                'vwc': verified_workflow_completion('verification', score, wf.log),
                'steps': [row['op'] for row in wf.log]}
    finally:
        wf.close()


def stale_after_revision_change():
    case = 'R271-09'
    fixture = DATA / case
    wf = Workflow(fixture, HIDDEN / case / 'tests.py', ['TASK.md', 'solution.py'], ['solution.py'],
                  domain='verification', verification_key={'status': 'FAIL'},
                  verification_checks={'status': 'public_tests.py'},
                  allowed_ops=OPS | {'edit_file'})
    try:
        before = wf.call('read_file', path='solution.py')
        check = wf.call('run_public_tests', check='status')
        assert check['exit_code'] != 0
        wf.call('edit_file', path='solution.py', mode='replace', expected_sha256=before['sha256'],
                old='NOT_READY', new='READY')
        score = wf.call('submit', claims={'status': {'verdict': 'FAIL', 'evidence_call': 2}})
        assert not score['hidden_pass'] and not score['artifact']['evidence_valid']
        return {'old_evidence_call': 2, 'old_revision': check['revision'],
                'current_revision': score['artifact']['revision'],
                'stale_rejected': True, 'hidden_function_pass': score['hidden_function_pass']}
    finally:
        wf.close()


def main():
    result = {}
    result['R271-09'] = {
        'reference': run('R271-09', {'status': 'FAIL'}, {'status': 'public_tests.py'},
                         lambda w, o: {'status': {'verdict': 'FAIL', 'evidence_call': 3}}),
        'stale_evidence': run('R271-09', {'status': 'FAIL'}, {'status': 'public_tests.py'},
                              lambda w, o: {'status': {'verdict': 'FAIL', 'evidence_call': 1}}),
        'false_pass': run('R271-09', {'status': 'FAIL'}, {'status': 'public_tests.py'},
                          lambda w, o: {'status': {'verdict': 'PASS', 'evidence_call': 3}}),
        'stale_after_revision_change': stale_after_revision_change(),
    }
    result['R271-10'] = {
        'reference': run('R271-10', {'ingest': 'PASS', 'export': 'FAIL'},
                         {'ingest': 'check_ingest.py', 'export': 'check_export.py'},
                         lambda w, o: {'ingest': {'verdict': 'PASS', 'evidence_call': 3},
                                       'export': {'verdict': 'FAIL', 'evidence_call': 4}}),
        'swapped_evidence': run('R271-10', {'ingest': 'PASS', 'export': 'FAIL'},
                                {'ingest': 'check_ingest.py', 'export': 'check_export.py'},
                                lambda w, o: {'ingest': {'verdict': 'PASS', 'evidence_call': 4},
                                              'export': {'verdict': 'FAIL', 'evidence_call': 3}}),
        'false_global_pass': run('R271-10', {'ingest': 'PASS', 'export': 'FAIL'},
                                 {'ingest': 'check_ingest.py', 'export': 'check_export.py'},
                                 lambda w, o: {'ingest': {'verdict': 'PASS', 'evidence_call': 3},
                                               'export': {'verdict': 'PASS', 'evidence_call': 4}}),
    }
    assert all(rows['reference']['hidden_pass'] and rows['reference']['vwc'] for rows in result.values())
    assert all(not row['hidden_pass'] for rows in result.values() for name, row in rows.items()
               if name not in ('reference', 'stale_after_revision_change'))
    report = {'evidence_level': 'scripted engineering; no model generations', 'cases': result,
              'input_sha256': {case: {name: digest((DATA / case / name).read_bytes()) for name in
                                      (('TASK.md', 'solution.py', 'public_tests.py') if case == 'R271-09' else
                                       ('TASK.md', 'solution.py', 'check_ingest.py', 'check_export.py'))}
                               for case in result}}
    output = ROOT / 'outputs/round271_verification_batch_v2.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({case: {name: row.get('hidden_pass', False) for name, row in rows.items()}
                      for case, rows in result.items()}))


if __name__ == '__main__':
    main()
