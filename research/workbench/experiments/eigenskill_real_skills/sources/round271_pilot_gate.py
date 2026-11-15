"""Read-only gate manifest for the eight author development fixtures."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/round271_development_projects'
HIDDEN = ROOT / 'data/round271_hidden_checks'
IDS = ('R271-04', 'R271-05', 'R271-09', 'R271-10',
       'R271-17', 'R271-18', 'R271-25', 'R271-26')


def read(name):
    return json.loads((ROOT / 'outputs' / name).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    briefs = {row['scenario_id']: row for row in json.loads(
        (ROOT / 'data/round271_scenario_candidate_briefs_v1.json').read_text(encoding='utf-8'))['scenarios']}
    triage = {}
    with (ROOT / 'data/round271_scenario_overlap_triage_v1.csv').open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            if row['rank'] == '1':
                triage[row['scenario_id']] = {'historical_task': row['historical_task'],
                                               'lexical_score': row['lexical_score']}
    r05 = read('round271_r05_fixture_check_v2.json')
    non_mcp = read('round271_first_batch_non_mcp_v1.json')['cases']
    verification = read('round271_verification_batch_v2.json')['cases']
    mcp = read('round271_mcp_first_batch_v1.json')['cases']
    rows = []
    for case in IDS:
        project_files = sorted(p for p in (DATA / case).iterdir() if p.is_file())
        hidden_files = sorted(p for p in (HIDDEN / case).iterdir() if p.is_file())
        assert project_files and hidden_files
        if case == 'R271-05':
            ok = r05['variants']['reference']['hidden_pass'] and r05['reference_trace']['vwc']
            negative = sum(not row['hidden_pass'] for name, row in r05['variants'].items() if name != 'reference')
        elif case in non_mcp:
            item = non_mcp[case]
            ok = item['variants']['reference_solution.py']['hidden_pass'] and item['reference_trace']['vwc']
            negative = sum(not row['hidden_pass'] for name, row in item['variants'].items()
                           if name != 'reference_solution.py')
        elif case in verification:
            item = verification[case]
            ok = item['reference']['hidden_pass'] and item['reference']['vwc']
            negative = sum(not row.get('hidden_pass', False) for name, row in item.items() if name != 'reference')
        else:
            item = mcp[case]
            ok = item['variants']['reference_server.py']['hidden']['mcp_pass'] and item['reference_trace']['vwc']
            negative = sum(not item['variants'][name]['hidden']['mcp_pass'] for name in ('server.py', 'mutant_server.py'))
        assert ok and negative >= 2, (case, ok, negative)
        rows.append({'scenario_id': case, 'domain': briefs[case]['domain'],
                     'family_candidate': briefs[case]['semantic_family_candidate'],
                     'reference_workflow_pass': bool(ok), 'negative_controls_rejected': negative,
                     'top_lexical_neighbor': triage[case],
                     'project_files': {p.name: sha(p) for p in project_files},
                     'hidden_files': {p.name: sha(p) for p in hidden_files},
                     'independent_semantic_review': False, 'skill_relation_review': False})
    counts = {domain: sum(row['domain'] == domain for row in rows)
              for domain in ('debugging', 'verification', 'tdd', 'mcp')}
    assert counts == {'debugging': 2, 'verification': 2, 'tdd': 2, 'mcp': 2}
    report = {'evidence_level': 'author development fixture engineering only',
              'scenario_count': len(rows), 'counts': counts, 'model_generations_on_new_scenarios': 0,
              'human_scenario_reviews': 0, 'human_rule_reviews': 0,
              'all_reference_workflows_pass': True, 'all_have_two_rejected_negative_controls': True,
              'rows': rows}
    out = ROOT / 'outputs/round271_first_eight_pilot_gate_v1.json'
    if out.exists():
        raise FileExistsError(out)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('scenario_count', 'counts',
                                                   'all_reference_workflows_pass',
                                                   'all_have_two_rejected_negative_controls')}))


if __name__ == '__main__':
    main()
