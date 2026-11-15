"""Upgrade source-bound author candidates without claiming independent semantic review."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'data/round271_semantic_rule_candidates_v1.json'
OUTPUT = ROOT / 'data/round271_semantic_rule_candidates_v2.json'
REVIEW = ROOT / 'data/round271_rule_semantic_review_blank_v2.csv'

# Kinds describe author-proposed scheduling constraints, not verified source claims.
EDGES = {
    'DBG-02': [('DBG-01', 'conditional_dependency', 'failure_reproduction_absent')],
    'DBG-03': [('DBG-02', 'conditional_dependency', 'cause_not_localized')],
    'DBG-04': [('DBG-03', 'conditional_dependency', 'edit_required')],
    'VER-02': [('VER-01', 'optional_guidance', 'claim_not_predefined')],
    'VER-03': [('VER-02', 'hard_dependency', 'verification_result_required')],
    'VER-04': [('VER-03', 'hard_dependency', 'evidence_required')],
    'TDD-02': [('TDD-01', 'hard_dependency', 'candidate_test_required')],
    'TDD-03': [('TDD-02', 'hard_dependency', 'red_test_required')],
    'TDD-04': [('TDD-03', 'hard_dependency', 'implementation_change_required')],
    'MCP-02': [('MCP-01', 'conditional_dependency', 'tool_schema_missing')],
    'MCP-03': [('MCP-01', 'conditional_dependency', 'tool_schema_missing')],
    'MCP-04': [('MCP-01', 'optional_guidance', 'tool_schema_missing'),
               ('MCP-02', 'conditional_dependency', 'pagination_required'),
               ('MCP-03', 'conditional_dependency', 'invalid_input_path_required')],
}

# Exception alternatives are explicit author interpretations. The cited line below is
# recorded separately so a reviewer can reject any leap from text to operational rule.
EXCEPTIONS = {
    'DBG-01': [('reliable_reproduction_already_provided',
                'Use the supplied reproduction evidence; do not spend a call reproducing it again.', 62)],
    'VER-04': [('evidence_does_not_support_pass',
                'Report the actual failing or uncertain status with cited evidence.', 31)],
    'TDD-02': [('candidate_test_errors_instead_of_assertion_failure',
                'Repair the test or its setup, then rerun until it fails for the intended behavior.', 128)],
    'MCP-02': [('result_set_is_bounded_and_complete',
                'Pagination may be unnecessary; reviewer must assess this exception.', 121)],
}

TAGS = {
    'DBG-01': ['reproduce', 'symptom', 'failure'],
    'DBG-02': ['trace', 'component', 'root cause'],
    'DBG-03': ['fix', 'patch', 'edit'],
    'DBG-04': ['verify', 'retest', 'regression'],
    'VER-01': ['claim', 'requirement', 'status'],
    'VER-02': ['run check', 'test', 'current revision'],
    'VER-03': ['result', 'exit code', 'evidence'],
    'VER-04': ['verdict', 'report', 'pass', 'fail'],
    'TDD-01': ['test first', 'test file', 'behavior'],
    'TDD-02': ['red', 'fail', 'assertion'],
    'TDD-03': ['implement', 'fix', 'green'],
    'TDD-04': ['suite', 'regression', 'other tests'],
    'MCP-01': ['schema', 'tool', 'argument'],
    'MCP-02': ['pagination', 'cursor', 'records'],
    'MCP-03': ['invalid', 'error', 'reject'],
    'MCP-04': ['transport', 'stdio', 'initialize', 'test'],
}

STATE_HINTS = {
    'DBG-01': ['failure_unreproduced'], 'DBG-02': ['failure_reproduced'],
    'DBG-03': ['cause_localized'], 'DBG-04': ['edit_committed'],
    'VER-01': ['claim_pending'], 'VER-02': ['check_not_run'],
    'VER-03': ['check_result_available'], 'VER-04': ['evidence_inspected'],
    'TDD-01': ['candidate_test_absent'], 'TDD-02': ['candidate_test_created'],
    'TDD-03': ['candidate_test_red'], 'TDD-04': ['candidate_test_green'],
    'MCP-01': ['schema_missing'], 'MCP-02': ['pagination_failed'],
    'MCP-03': ['invalid_call_accepted'], 'MCP-04': ['service_edited'],
}


def source_line(path, number):
    raw = path.read_bytes()
    lines = raw.decode('utf-8').splitlines()
    if not 1 <= number <= len(lines):
        raise ValueError(f'invalid source line: {path}:{number}')
    return hashlib.sha256(raw).hexdigest(), lines[number - 1].strip()


def build():
    previous = json.loads(INPUT.read_text(encoding='utf-8'))
    ids = {row['unit_id'] for row in previous['units']}
    if len(ids) != previous['unit_count']:
        raise ValueError('duplicate unit ID')
    units = []
    for row in previous['units']:
        name = row['unit_id']
        path = ROOT / Path(row['source_path'].replace('\\', '/'))
        digest, quote = source_line(path, row['source_line'])
        if digest != row['source_sha256'] or quote != row['source_quote']:
            raise ValueError(f'source changed: {name}')
        deps = [{'unit_id': target, 'kind': kind, 'condition': condition}
                for target, kind, condition in EDGES.get(name, [])]
        if {d['unit_id'] for d in deps} != set(row['order_dependencies']):
            raise ValueError(f'dependency migration mismatch: {name}')
        alternatives = []
        for condition, action, line in EXCEPTIONS.get(name, []):
            ex_hash, ex_quote = source_line(path, line)
            if ex_hash != digest:
                raise ValueError(f'exception source changed: {name}')
            alternatives.append({'condition': condition, 'alternative_action': action,
                'source_line': line, 'source_quote': ex_quote,
                'claim_status': 'author_interpretation_unreviewed'})
        units.append({'unit_id': name, 'domain': row['domain'],
            'source_claim': {'path': str(path.relative_to(ROOT)).replace('\\', '/'),
                             'sha256': digest, 'line': row['source_line'], 'quote': quote},
            'author_interpretation': {'trigger': row['trigger'], 'action': row['action'],
                                      'precondition': row['precondition']},
            'testable_operationalization': {'observable_check': row['observable_check'],
                'status': 'author_proposal_unreviewed'},
            'dependencies': deps, 'exception_paths': alternatives,
            'selection_tags': TAGS[name], 'state_hints': STATE_HINTS[name],
            'review_status': 'author_candidate_unreviewed'})
    return {'schema_version': 'r271-rule-unit-v2', 'source_v1_sha256': hashlib.sha256(INPUT.read_bytes()).hexdigest(),
        'status': 'author_candidate_unreviewed', 'unit_count': len(units),
        'caution': 'Source claim, interpretation and operationalization are separate; no independent reviewer approved any unit.',
        'units': units}


def validate(document):
    ids = {row['unit_id'] for row in document['units']}
    if len(ids) != len(document['units']):
        raise ValueError('duplicate IDs')
    graph = {}
    for row in document['units']:
        if row['review_status'] != 'author_candidate_unreviewed':
            raise ValueError('unexpected review status')
        graph[row['unit_id']] = []
        for edge in row['dependencies']:
            if edge['unit_id'] not in ids or edge['kind'] not in {
                'hard_dependency', 'conditional_dependency', 'optional_guidance'}:
                raise ValueError('invalid dependency')
            graph[row['unit_id']].append(edge['unit_id'])
    done, active = set(), set()
    def visit(name):
        if name in active:
            raise ValueError('dependency cycle')
        if name in done:
            return
        active.add(name)
        for child in graph[name]:
            visit(child)
        active.remove(name)
        done.add(name)
    for name in graph:
        visit(name)


def main():
    if OUTPUT.exists() or REVIEW.exists():
        raise FileExistsError('v2 artifact already exists')
    document = build()
    validate(document)
    OUTPUT.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with REVIEW.open('w', newline='', encoding='utf-8-sig') as handle:
        writer = csv.writer(handle)
        writer.writerow(['reviewer_id', 'unit_id', 'source_fidelity', 'trigger_precondition_valid',
            'dependency_type_valid', 'exception_path_valid', 'operationalization_appropriate',
            'task_relation', 'evidence_note'])
        for row in document['units']:
            writer.writerow(['', row['unit_id'], '', '', '', '', '', '', ''])
    print(json.dumps({'units': document['unit_count'],
        'typed_edges': sum(len(row['dependencies']) for row in document['units']),
        'exception_paths': sum(len(row['exception_paths']) for row in document['units'])}))


if __name__ == '__main__':
    main()
