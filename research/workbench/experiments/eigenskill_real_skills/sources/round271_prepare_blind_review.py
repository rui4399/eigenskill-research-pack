"""Prepare empty independent review sheets; never assign human judgments."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'data/round271_review_packets_v1'


def write(path, fields, rows):
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    scenarios = json.loads((ROOT / 'data/round271_scenario_candidate_briefs_v1.json').read_text(encoding='utf-8'))['scenarios']
    units = json.loads((ROOT / 'data/round271_semantic_rule_candidates_v2.json').read_text(encoding='utf-8'))['units']
    skills = ['debugging', 'verification', 'tdd', 'mcp']
    stage1 = [{'scenario_id': s['scenario_id'], 'domain_candidate': s['domain'],
               'family_candidate': s['semantic_family_candidate'], 'task_summary': s['initial_task_or_defect'],
               'demand_complete': '', 'family_label': '', 'historical_overlap': '',
               'overlap_task_id': '', 'review_note': ''} for s in scenarios]
    stage2 = [{'scenario_id': s['scenario_id'], 'skill_domain': skill, 'applicability': '',
               'irrelevance': '', 'conflict': '', 'acceptance_coverage': '', 'evidence_note': ''}
              for s in scenarios for skill in skills]
    rules = [{'unit_id': u['unit_id'], 'domain': u['domain'],
              'source_path': u['source_claim']['path'], 'source_line': u['source_claim']['line'],
              'source_quote': u['source_claim']['quote'],
              'author_trigger': u['author_interpretation']['trigger'],
              'author_action': u['author_interpretation']['action'],
              'observable_check': u['testable_operationalization']['observable_check'],
              'dependency_json': json.dumps(u['dependencies'], ensure_ascii=False),
              'exception_json': json.dumps(u['exception_paths'], ensure_ascii=False),
              'source_fidelity': '', 'trigger_valid': '', 'dependency_valid': '',
              'exception_valid': '', 'operationalization_valid': '', 'evidence_note': ''}
             for u in units]
    for reviewer in ('A', 'B'):
        folder = DEST / f'reviewer_{reviewer}'
        write(folder / 'stage1_scenario_semantics.csv', list(stage1[0]), stage1)
        write(folder / 'stage2_skill_relations.csv', list(stage2[0]), stage2)
        write(folder / 'rule_semantics.csv', list(rules[0]), rules)
    print(json.dumps({'reviewers': 2, 'stage1_rows_per_reviewer': len(stage1),
                      'stage2_rows_per_reviewer': len(stage2), 'rule_rows_per_reviewer': len(rules),
                      'completed_reviews': 0}))


if __name__ == '__main__':
    main()
