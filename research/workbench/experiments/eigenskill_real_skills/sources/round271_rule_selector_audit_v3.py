"""Boundary audit for unreviewed rule selection, never a functional experiment."""
import hashlib
import json

from round271_budgeted_rule_selector import DEFAULT_TOKENIZER, ROOT, load_rules, select


def main():
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(DEFAULT_TOKENIZER, local_files_only=True, trust_remote_code=True)
    doc, manifest = load_rules(allow_unreviewed=True)
    by_id = {unit['unit_id']: unit for unit in doc['units']}
    cases = [
        ('tdd_dependency', 'tdd', 'Implement the fix after a red test.', {'flags': ['candidate_test_red']}, 512, 'state'),
        ('debug_conditional', 'debugging', 'Trace the root cause of the failure.',
         {'flags': ['failure_reproduction_absent']}, 512, 'state'),
        ('debug_exception', 'debugging', 'Reproduce and diagnose the failure.',
         {'flags': ['reliable_reproduction_already_provided']}, 512, 'state'),
        ('mcp_small', 'mcp', 'Fix pagination cursor.', {'flags': ['pagination_failed', 'pagination_required']}, 128, 'state'),
    ]
    results = []
    for name, skill, task, history, budget, method in cases:
        pack = select(doc, tokenizer, skill, task, history, budget, method)
        selected = set(pack['rule_ids'])
        assert pack['package_tokens'] == len(tokenizer.encode(pack['package'], add_special_tokens=False))
        assert pack['package_tokens'] <= budget and pack['sum_rule_costs'] <= budget
        for unit_id in selected:
            unit = by_id[unit_id]
            assert pack['rule_sources'][unit_id] == unit['source_claim']
            for edge in unit['dependencies']:
                if edge['kind'] == 'hard_dependency' or (edge['kind'] == 'conditional_dependency'
                                                         and edge['condition'] in history['flags']):
                    assert edge['unit_id'] in selected or edge['unit_id'] in history.get('completed_rule_ids', [])
        if name == 'tdd_dependency':
            assert {'TDD-01', 'TDD-02', 'TDD-03'} <= selected
        if name == 'debug_conditional':
            assert 'DBG-02' in selected and 'DBG-01' in selected
        if name == 'debug_exception':
            assert 'DBG-01' in selected
            assert 'Use the supplied reproduction evidence' in pack['package']
            assert 'Determine the exact steps' not in pack['package']
        if name == 'mcp_small':
            assert 'MCP-02' in selected and 'MCP-03' not in selected
        results.append({'case': name, 'rule_ids': pack['rule_ids'], 'package_tokens': pack['package_tokens'],
                        'active_exceptions': pack['active_exceptions']})
    matrix = []
    for name, skill, task, history, _, _ in cases:
        for budget in (128, 256, 512):
            for method in ('static', 'task', 'state'):
                pack = select(doc, tokenizer, skill, task, history, budget, method)
                assert pack['package_tokens'] == len(tokenizer.encode(pack['package'], add_special_tokens=False))
                assert pack['package_tokens'] <= budget and pack['sum_rule_costs'] <= budget
                assert set(pack['rule_ids']) == set(pack['rule_sources'])
                matrix.append({'case': name, 'budget': budget, 'method': method,
                               'rule_ids': pack['rule_ids'], 'package_tokens': pack['package_tokens']})
    try:
        load_rules()
    except ValueError as exc:
        assert 'unreviewed' in str(exc)
    else:
        raise AssertionError('unreviewed manifest was accepted by default')
    report = {'evidence_level': 'engineering boundary audit, unreviewed author rules',
              'model_generations': 0, 'functional_outcomes': 0,
              'manifest_sha256': manifest, 'tokenizer': DEFAULT_TOKENIZER, 'cases': results,
              'matrix': matrix}
    output = ROOT / 'outputs/round271_rule_selector_audit_v5.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'cases': len(results), 'matrix_packs': len(matrix), 'manifest_sha256': manifest,
                      'report_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
