"""Make blind review sheets from executable task text, never model outcomes."""
import csv
import hashlib
import io
import json
from pathlib import Path

from round271_rule_quality_pilot import DOMAINS, IDS, ROOT, RULE_FIELDS

OUT = ROOT / 'data/round271_review_packets_v2'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def csv_text(rows, columns):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    units_raw = (ROOT / 'data/round271_semantic_rule_candidates_v2.json').read_bytes()
    units = json.loads(units_raw)['units']
    briefs_raw = (ROOT / 'data/round271_scenario_candidate_briefs_v1.json').read_bytes()
    briefs = {row['scenario_id']: row for row in json.loads(briefs_raw)['scenarios']}
    nearest = {}
    with (ROOT / 'data/round271_scenario_overlap_triage_v1.csv').open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['rank'] == '1' and row['scenario_id'] in IDS:
                nearest[row['scenario_id']] = row['historical_task']
    tasks = {}
    task_sha = {}
    stage1 = []
    for case in IDS:
        raw = (ROOT / 'data/round271_development_projects' / case / 'TASK.md').read_bytes()
        tasks[case] = raw.decode('utf-8').strip()
        task_sha[case] = sha(raw)
        path = nearest[case]
        previous = (ROOT / path).read_text(encoding='utf-8').strip()
        stage1.append({'scenario_id': case, 'domain_candidate': DOMAINS[case],
                       'family_candidate': briefs[case]['semantic_family_candidate'],
                       'task_text': tasks[case], 'task_sha256': task_sha[case],
                       'nearest_prior_task_path': path, 'nearest_prior_task_text': previous,
                       'demand_complete_yes_no': '', 'family_label': '',
                       'semantic_overlap_yes_no': '', 'overlap_rationale': ''})
    skill_paths = {domain: next(unit['source_claim']['path'] for unit in units if unit['domain'] == domain)
                   for domain in set(DOMAINS.values())}
    stage2 = [{'scenario_id': case, 'task_text': tasks[case], 'skill_domain': domain,
               'skill_source_path': skill_paths[domain],
               'applicable_yes_no': '', 'irrelevant_yes_no': '', 'conflict_yes_no': '',
               'coverage_note': '', 'evidence_note': ''}
              for case in IDS for domain in ('debugging', 'verification', 'tdd', 'mcp')]
    pairs = [{'scenario_id': case, 'scenario_domain_candidate': DOMAINS[case],
              'task_text': tasks[case], 'rule_id': unit['unit_id'],
              'rule_domain': unit['domain'], 'source_claim': unit['source_claim']['quote'],
              'author_action': unit['author_interpretation']['action'],
              'dependency_ids': ';'.join(edge['unit_id'] for edge in unit['dependencies']),
              'applicable_yes_no': '', 'required_yes_no': '',
              'applicable_dependency_ids': '', 'exception_condition': '', 'evidence_note': ''}
             for case in IDS for unit in units]
    semantics = [{'unit_id': unit['unit_id'], 'domain': unit['domain'],
                  'source_path': unit['source_claim']['path'],
                  'source_sha256': unit['source_claim']['sha256'],
                  'source_line': unit['source_claim']['line'],
                  'source_quote': unit['source_claim']['quote'],
                  'author_trigger': unit['author_interpretation']['trigger'],
                  'author_action': unit['author_interpretation']['action'],
                  'observable_check': unit['testable_operationalization']['observable_check'],
                  'dependency_json': json.dumps(unit['dependencies'], ensure_ascii=False),
                  'exception_json': json.dumps(unit['exception_paths'], ensure_ascii=False),
                  **{field: '' for field in RULE_FIELDS}, 'evidence_note': ''} for unit in units]
    for reviewer in ('A', 'B'):
        folder = OUT / f'reviewer_{reviewer}'
        folder.mkdir(parents=True)
        for name, rows in [('stage1_scenario_semantics.csv', stage1),
                           ('stage2_skill_relations.csv', stage2),
                           ('pilot_rule_task_labels.csv', pairs),
                           ('rule_semantics.csv', semantics)]:
            (folder / name).write_text(csv_text(rows, list(rows[0])), encoding='utf-8-sig')
    pair_arbitration = [{'scenario_id': row['scenario_id'], 'rule_id': row['rule_id'],
                         'reviewer_a_label': '', 'reviewer_b_label': '',
                         'arbitrated_applicable': '', 'arbitrated_required': '',
                         'arbitrated_dependency_ids': '', 'disagreement_note': ''} for row in pairs]
    (OUT / 'pilot_rule_task_arbitration_blank.csv').write_text(
        csv_text(pair_arbitration, list(pair_arbitration[0])), encoding='utf-8-sig')
    rule_arbitration = [{'unit_id': unit['unit_id'], **{field: '' for field in RULE_FIELDS},
                         'evidence_note': ''} for unit in units]
    (OUT / 'rule_semantics_arbitration_blank.csv').write_text(
        csv_text(rule_arbitration, list(rule_arbitration[0])), encoding='utf-8-sig')
    manifest = {'status': 'blank independent human review packet', 'scenario_count': len(IDS),
                'skill_relations_per_reviewer': len(stage2),
                'rule_task_pairs_per_reviewer': len(pairs), 'rule_units_per_reviewer': len(semantics),
                'task_sha256': task_sha, 'rule_manifest_sha256': sha(units_raw),
                'pilot_packs_sha256': sha((ROOT / 'outputs/round271_first_eight_rule_packs_v1.json').read_bytes()),
                'scenario_briefs_sha256': sha(briefs_raw),
                'instruction': 'Review stage 1 before stage 2. Keep reviewers separate; do not view model outcomes. Preserve original files and record disagreements in arbitration.'}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'scenarios': len(IDS), 'skill_relations_per_reviewer': len(stage2),
                      'rule_task_pairs_per_reviewer': len(pairs), 'rule_units_per_reviewer': len(semantics),
                      'completed_human_reviews': 0, 'output': str(OUT)}))


if __name__ == '__main__':
    main()
