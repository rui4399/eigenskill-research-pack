"""Empty blind rule-task labels for the eight author development scenarios."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/round271_review_packets_v1'
PILOT = ('R271-04', 'R271-05', 'R271-09', 'R271-10',
         'R271-17', 'R271-18', 'R271-25', 'R271-26')


def write(path, rows):
    if path.exists():
        raise FileExistsError(path)
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    scenarios = {row['scenario_id']: row for row in json.loads(
        (ROOT / 'data/round271_scenario_candidate_briefs_v1.json').read_text(encoding='utf-8'))['scenarios']}
    units = json.loads((ROOT / 'data/round271_semantic_rule_candidates_v2.json').read_text(encoding='utf-8'))['units']
    rows = []
    for case in PILOT:
        scenario = scenarios[case]
        for unit in units:
            rows.append({'scenario_id': case, 'scenario_domain_candidate': scenario['domain'],
                         'task_summary': scenario['initial_task_or_defect'], 'rule_id': unit['unit_id'],
                         'rule_domain': unit['domain'], 'source_claim': unit['source_claim']['quote'],
                         'author_action': unit['author_interpretation']['action'],
                         'dependency_ids': ';'.join(edge['unit_id'] for edge in unit['dependencies']),
                         'applicable_yes_no': '', 'required_yes_no': '',
                         'applicable_dependency_ids': '', 'exception_condition': '', 'evidence_note': ''})
    for reviewer in ('A', 'B'):
        write(OUT / f'reviewer_{reviewer}' / 'pilot_rule_task_labels.csv', rows)
    arbitration = [{'scenario_id': row['scenario_id'], 'rule_id': row['rule_id'],
                    'reviewer_a_label': '', 'reviewer_b_label': '', 'arbitrated_applicable': '',
                    'arbitrated_required': '', 'arbitrated_dependency_ids': '', 'disagreement_note': ''}
                   for row in rows]
    write(OUT / 'pilot_rule_task_arbitration_blank.csv', arbitration)
    print(json.dumps({'scenarios': len(PILOT), 'rules': len(units), 'pairs_per_reviewer': len(rows),
                      'completed_human_labels': 0,
                      'rule_manifest_sha256': hashlib.sha256((ROOT / 'data/round271_semantic_rule_candidates_v2.json').read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
