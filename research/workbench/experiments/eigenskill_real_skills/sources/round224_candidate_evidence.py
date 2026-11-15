"""Export existing candidate records without generation or rescoring."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    model = 'Qwen3.5-0.8B'
    source = ROOT / f'outputs/round191_{model}_control_behavior.jsonl'
    audit = json.loads((ROOT / f'outputs/round191_{model}_audit.json').read_text())
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    assert audit['audit_passed'] and digest == audit['raw_sha256']
    tasks = {'property-sort-oracle', 'debug-expired-lock', 'mcp-structured-json-parity'}
    conditions = {'none', 'format-control', 'verification-before-completion',
                  'structure-control:verification-before-completion'}
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    selected = [r for r in rows if r['task'] in tasks and r['condition'] in conditions]
    assert len(selected) == 12
    assert len({(r['task'], r['condition']) for r in selected}) == 12
    for r in selected:
        assert r['prompt_tokens'] + r['max_new_tokens'] <= r['context_budget']
        assert not r['budget_reached']
    result = dict(source=str(source.relative_to(ROOT)), source_sha256=digest,
                  records=selected, generation_count=0, rescored=False,
                  scope='Existing frozen regression outcomes; not general correctness proof.')
    target = ROOT / 'outputs/round224_candidate_evidence.json'
    with target.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(dict(records=len(selected), source_sha256=digest,
                          complete_input_checks=True, output_budget_hits=0)))

if __name__ == '__main__':
    main()
