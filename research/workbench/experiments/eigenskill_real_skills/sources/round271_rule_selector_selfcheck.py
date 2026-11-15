"""Token-accurate engineering checks for three rule-selection baselines."""
import hashlib
import json
from pathlib import Path

from round271_budgeted_rule_selector import DEFAULT_TOKENIZER, ROOT, load_rules, select

CASES = [
    ('mcp_pagination', 'mcp', 'Repair MCP pagination cursor for ordered records.',
     {'flags': ['pagination_failed', 'pagination_required'], 'completed_rule_ids': []}),
    ('mcp_after_edit', 'mcp', 'Check the service after an implementation change.',
     {'flags': ['service_edited'], 'completed_rule_ids': []}),
    ('tdd_after_red', 'tdd', 'The candidate test failed as expected; make a minimal implementation change.',
     {'flags': ['candidate_test_red'], 'completed_rule_ids': ['TDD-01', 'TDD-02']}),
    ('verification_verdict', 'verification', 'The latest test result is available; report a supported verdict.',
     {'flags': ['evidence_inspected'], 'completed_rule_ids': ['VER-01', 'VER-02', 'VER-03']}),
]


def main():
    output = ROOT / 'outputs/round271_budgeted_rule_selector_selfcheck_v2.json'
    if output.exists():
        raise FileExistsError(output)
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(DEFAULT_TOKENIZER, local_files_only=True, trust_remote_code=True)
    document, manifest_hash = load_rules(allow_unreviewed=True)
    outputs = []
    allowed = {row['unit_id'] for row in document['units']}
    for case_id, skill, task, history in CASES:
        for budget in (128, 256, 512):
            for method in ('static', 'task', 'state'):
                result = select(document, tokenizer, skill, task, history, budget, method)
                assert result['package_tokens'] <= budget
                assert result['sum_rule_costs'] <= budget
                assert set(result['rule_ids']) <= allowed
                assert all(f'[{name}]' in result['package'] for name in result['rule_ids'])
                outputs.append({'case_id': case_id, **result})
    comparisons = {}
    for case_id, *_ in CASES:
        for budget in (128, 256, 512):
            rows = {row['method']: row for row in outputs
                    if row['case_id'] == case_id and row['budget'] == budget}
            comparisons[f'{case_id}:{budget}'] = {method: rows[method]['rule_ids']
                                                 for method in ('static', 'task', 'state')}
    distinct = any(len({frozenset(ids) for ids in methods.values()}) > 1
                   for methods in comparisons.values())
    assert distinct, 'all baselines returned the same rule sets'
    report = {'model_generations': 0, 'functional_outcomes': 0,
              'rule_manifest_sha256': manifest_hash, 'tokenizer': DEFAULT_TOKENIZER,
              'tokenizer_class': type(tokenizer).__name__, 'case_count': len(CASES),
              'pack_count': len(outputs), 'at_least_one_rule_set_difference': distinct,
              'comparisons': comparisons, 'packs': outputs,
              'warning': 'Unreviewed author rule candidates; this validates budgets and traceability only.'}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'pack_count': len(outputs), 'method_difference': distinct,
                      'manifest_sha256': manifest_hash, 'report_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
