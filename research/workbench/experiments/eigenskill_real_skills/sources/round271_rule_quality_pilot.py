"""Prepare development-only rule packs and score them against adjudicated human labels.

No reviewer labels are inferred. The score command refuses incomplete or
semantically rejected rules. This is a rule-selection diagnostic, not Skill
functional efficacy or model-conditioned adaptation.
"""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path

from round271_budgeted_rule_selector import DEFAULT_TOKENIZER, ROOT, load_rules, select

IDS = ('R271-04', 'R271-05', 'R271-09', 'R271-10',
       'R271-17', 'R271-18', 'R271-25', 'R271-26')
DOMAINS = {'R271-04': 'debugging', 'R271-05': 'debugging',
           'R271-09': 'verification', 'R271-10': 'verification',
           'R271-17': 'tdd', 'R271-18': 'tdd',
           'R271-25': 'mcp', 'R271-26': 'mcp'}
RULE_FIELDS = ('source_fidelity', 'trigger_valid', 'dependency_valid',
               'exception_valid', 'operationalization_valid')
REVIEW = ROOT / 'data/round271_review_packets_v2'
PACKS = ROOT / 'outputs/round271_first_eight_rule_packs_v1.json'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def write_once(path, content):
    with path.open('x', encoding='utf-8', newline='') as stream:
        stream.write(content)


def prepare(args):
    from transformers import AutoTokenizer

    doc, rules_hash = load_rules(allow_unreviewed=args.allow_unreviewed_engineering)
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True,
                                              trust_remote_code=True)
    rows = []
    task_hashes = {}
    for case in IDS:
        task_path = ROOT / 'data/round271_development_projects' / case / 'TASK.md'
        raw = task_path.read_bytes()
        task_hashes[case] = sha(raw)
        task = raw.decode('utf-8')
        for budget in (128, 256, 512):
            for method in ('static', 'task', 'state'):
                pack = select(doc, tokenizer, DOMAINS[case], task, {'flags': []}, budget, method)
                rows.append({'scenario_id': case, 'domain': DOMAINS[case],
                             'method': method, 'budget': budget,
                             'rule_ids': pack['rule_ids'],
                             'package_tokens': pack['package_tokens'],
                             'package_sha256': sha(pack['package'].encode('utf-8')),
                             'rule_sources': pack['rule_sources'],
                             'history': pack['history']})
    assert len(rows) == 72
    result = {'evidence_level': 'author development rule-selection diagnostic only',
              'model_generations': 0, 'human_labels_completed': 0,
              'rule_manifest_sha256': rules_hash, 'task_sha256': task_hashes,
              'tokenizer': args.tokenizer, 'packs': rows}
    write_once(args.output, json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    arbitration = REVIEW / 'rule_semantics_arbitration_blank.csv'
    if not arbitration.exists():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=('unit_id', *RULE_FIELDS, 'evidence_note'))
        writer.writeheader()
        writer.writerows({'unit_id': unit['unit_id']} for unit in doc['units'])
        write_once(arbitration, stream.getvalue())
    print(json.dumps({'packs': len(rows), 'selected_rule_counts': {
        method: sum(len(row['rule_ids']) for row in rows if row['method'] == method)
        for method in ('static', 'task', 'state')}, 'output': str(args.output)}))


def unique(rows, fields, expected, name):
    indexed = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in indexed:
            raise ValueError(f'duplicate {name}: {key}')
        indexed[key] = row
    if set(indexed) != expected:
        raise ValueError(f'{name} missing or extra keys: missing={len(expected-set(indexed))}, extra={len(set(indexed)-expected)}')
    return indexed


def yn(row, field, name):
    value = row[field].strip().lower()
    if value not in {'yes', 'no'}:
        raise ValueError(f'incomplete {name}: {field} must be yes/no')
    return value == 'yes'


def score(args):
    payload = json.loads(args.packs.read_text(encoding='utf-8'))
    doc, rules_hash = load_rules(allow_unreviewed=True)
    review_manifest = json.loads((args.review_root / 'manifest.json').read_text(encoding='utf-8'))
    if review_manifest['pilot_packs_sha256'] != sha(args.packs.read_bytes()):
        raise ValueError('rule packs changed after blind review packet was prepared')
    if review_manifest['rule_manifest_sha256'] != rules_hash:
        raise ValueError('review packet references a different rule manifest')
    if payload['rule_manifest_sha256'] != rules_hash:
        raise ValueError('rule manifest changed after pack generation')
    for case, old_hash in payload['task_sha256'].items():
        if sha((ROOT / 'data/round271_development_projects' / case / 'TASK.md').read_bytes()) != old_hash:
            raise ValueError(f'task changed after pack generation: {case}')
    by_id = {unit['unit_id']: unit for unit in doc['units']}
    pair_keys = {(case, unit_id) for case in IDS for unit_id in by_id}
    rule_keys = {(unit_id,) for unit_id in by_id}
    reviewer_pairs = {}
    for reviewer in ('A', 'B'):
        pair = unique(read_csv(args.review_root / f'reviewer_{reviewer}' / 'pilot_rule_task_labels.csv'),
                      ('scenario_id', 'rule_id'), pair_keys, f'reviewer {reviewer} pair labels')
        rules = unique(read_csv(args.review_root / f'reviewer_{reviewer}' / 'rule_semantics.csv'),
                       ('unit_id',), rule_keys, f'reviewer {reviewer} rule labels')
        reviewer_pairs[reviewer] = pair
        for key, row in pair.items():
            applicable = yn(row, 'applicable_yes_no', f'reviewer {reviewer} {key}')
            required = yn(row, 'required_yes_no', f'reviewer {reviewer} {key}')
            if required and not applicable:
                raise ValueError(f'required but inapplicable: reviewer {reviewer} {key}')
            if not row['evidence_note'].strip():
                raise ValueError(f'missing reviewer evidence note: {reviewer} {key}')
        for key, row in rules.items():
            for field in RULE_FIELDS:
                yn(row, field, f'reviewer {reviewer} {key}')
            if not row['evidence_note'].strip():
                raise ValueError(f'missing rule evidence note: {reviewer} {key}')

    pair_arb = unique(read_csv(args.review_root / 'pilot_rule_task_arbitration_blank.csv'),
                      ('scenario_id', 'rule_id'), pair_keys, 'pair arbitration')
    rule_arb = unique(read_csv(args.review_root / 'rule_semantics_arbitration_blank.csv'),
                      ('unit_id',), rule_keys, 'rule arbitration')
    invalid_rules = []
    for key, row in rule_arb.items():
        if not all(yn(row, field, f'rule arbitration {key}') for field in RULE_FIELDS):
            invalid_rules.append(key[0])
        if not row['evidence_note'].strip():
            raise ValueError(f'missing rule arbitration evidence note: {key}')
    if invalid_rules:
        raise ValueError(f'semantically rejected candidate rules; revise and regenerate packs: {invalid_rules}')

    gold = {}
    for key, row in pair_arb.items():
        applicable = yn(row, 'arbitrated_applicable', f'pair arbitration {key}')
        required = yn(row, 'arbitrated_required', f'pair arbitration {key}')
        for reviewer, field in (('A', 'reviewer_a_label'), ('B', 'reviewer_b_label')):
            original = reviewer_pairs[reviewer][key]
            expected = f"{original['applicable_yes_no'].strip().lower()}:{original['required_yes_no'].strip().lower()}"
            if row[field].strip().lower() != expected:
                raise ValueError(f'arbitration did not preserve reviewer {reviewer} labels: {key}')
        if required and not applicable:
            raise ValueError(f'arbitration required but inapplicable: {key}')
        if not row['disagreement_note'].strip():
            raise ValueError(f'missing arbitration rationale: {key}')
        deps = set(filter(None, (part.strip() for part in row['arbitrated_dependency_ids'].split(';'))))
        candidate = {edge['unit_id'] for edge in by_id[key[1]]['dependencies']}
        if not deps <= candidate or (deps and not applicable):
            raise ValueError(f'invalid applicable dependency IDs: {key}')
        gold[key] = {'applicable': applicable, 'required': required, 'dependencies': deps}

    totals = defaultdict(lambda: {'selected': 0, 'applicable_selected': 0,
                                 'required': 0, 'required_selected': 0,
                                 'dependency_edges': 0, 'dependency_satisfied': 0,
                                 'empty_packs': 0, 'scenarios': 0})
    details = []
    expected_packs = {(case, budget, method) for case in IDS for budget in (128, 256, 512)
                      for method in ('static', 'task', 'state')}
    indexed = unique(payload['packs'], ('scenario_id', 'budget', 'method'), expected_packs, 'packs')
    for (case, budget, method), pack in indexed.items():
        selected = set(pack['rule_ids'])
        if len(selected) != len(pack['rule_ids']) or not selected <= set(by_id):
            raise ValueError(f'invalid selected IDs: {case} {budget} {method}')
        if any(by_id[rule_id]['domain'] != DOMAINS[case] for rule_id in selected):
            raise ValueError(f'cross-domain rule selected: {case} {budget} {method}')
        if pack['package_tokens'] > budget:
            raise ValueError(f'over budget: {case} {budget} {method}')
        scope = [rule_id for rule_id in by_id if by_id[rule_id]['domain'] == DOMAINS[case]]
        applicable_selected = sum(gold[(case, rule_id)]['applicable'] for rule_id in selected)
        required = {rule_id for rule_id in scope if gold[(case, rule_id)]['required']}
        dependency_edges = [(rule_id, dependency) for rule_id in selected
                            for dependency in gold[(case, rule_id)]['dependencies']]
        satisfied = sum(dependency in selected or dependency in pack['history'].get('completed_rule_ids', [])
                        for _, dependency in dependency_edges)
        total = totals[(method, budget)]
        total['selected'] += len(selected)
        total['applicable_selected'] += applicable_selected
        total['required'] += len(required)
        total['required_selected'] += len(required & selected)
        total['dependency_edges'] += len(dependency_edges)
        total['dependency_satisfied'] += satisfied
        total['empty_packs'] += not selected
        total['scenarios'] += 1
        details.append({'scenario_id': case, 'budget': budget, 'method': method,
                        'selected': sorted(selected), 'applicable_selected': applicable_selected,
                        'required': len(required), 'required_selected': len(required & selected),
                        'dependency_edges': len(dependency_edges), 'dependency_satisfied': satisfied})

    summary = []
    for (method, budget), total in sorted(totals.items()):
        summary.append({'method': method, 'budget': budget, **total,
                        'rule_precision': total['applicable_selected'] / total['selected'] if total['selected'] else None,
                        'required_rule_recall': total['required_selected'] / total['required'] if total['required'] else None,
                        'dependency_validity': total['dependency_satisfied'] / total['dependency_edges']
                        if total['dependency_edges'] else None})
    report = {'evidence_level': 'adjudicated rule-selection quality on author development tasks',
              'caution': 'Reviewer independence and source fidelity require human provenance; no functional/model result.',
              'packs_sha256': sha(args.packs.read_bytes()),
              'review_file_sha256': {str(path.relative_to(args.review_root)): sha(path.read_bytes())
                                     for path in sorted(args.review_root.rglob('*.csv'))},
              'summary': summary, 'details': details}
    write_once(args.output, json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'scored_packs': len(details), 'output': str(args.output)}))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('--allow-unreviewed-engineering', action='store_true')
    prep.add_argument('--tokenizer', default=DEFAULT_TOKENIZER)
    prep.add_argument('--output', type=Path, default=PACKS)
    scoring = sub.add_parser('score')
    scoring.add_argument('--packs', type=Path, default=PACKS)
    scoring.add_argument('--review-root', type=Path, default=REVIEW)
    scoring.add_argument('--output', type=Path, default=ROOT / 'outputs/round271_first_eight_rule_quality_v1.json')
    args = parser.parse_args()
    {'prepare': prepare, 'score': score}[args.command](args)


if __name__ == '__main__':
    main()
