"""Deterministic rule-pack baselines on unreviewed candidate units; no efficacy claim."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from round271_rule_schema_v2 import validate

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / 'data/round271_semantic_rule_candidates_v2.json'
DEFAULT_TOKENIZER = '/home/rui/models/Qwen3.5-0.8B'


def source_integrity(units):
    cache = {}
    for unit in units:
        claim = unit['source_claim']
        path = ROOT / claim['path']
        if path not in cache:
            raw = path.read_bytes()
            cache[path] = (hashlib.sha256(raw).hexdigest(), raw.decode('utf-8').splitlines())
        digest, lines = cache[path]
        if digest != claim['sha256'] or lines[claim['line'] - 1].strip() != claim['quote']:
            raise ValueError(f'source integrity failed: {unit["unit_id"]}')


def load_rules(allow_unreviewed=False):
    raw = RULES.read_bytes()
    document = json.loads(raw)
    validate(document)
    source_integrity(document['units'])
    if not allow_unreviewed and any(unit['review_status'] != 'independently_reviewed' for unit in document['units']):
        raise ValueError('unreviewed rules require an explicit engineering-only override')
    return document, hashlib.sha256(raw).hexdigest()


def render(unit, state):
    interpretation = unit['author_interpretation']
    check = unit['testable_operationalization']['observable_check']
    active = [path for path in unit['exception_paths'] if path['condition'] in state['flags']]
    if len(active) > 1:
        raise ValueError(f'ambiguous exception state: {unit["unit_id"]}')
    if active:
        path = active[0]
        return f"[{unit['unit_id']}] If {path['condition']}; do {path['alternative_action']}"
    return (f"[{unit['unit_id']}] If {interpretation['trigger']}; do {interpretation['action']}.\n"
            f"Check: {check}.")


def matches(text, tag):
    return bool(re.search(r'(?<![\w])' + re.escape(tag.casefold()) + r'(?![\w])', text.casefold()))


def score(unit, method, task, state):
    if method == 'static':
        return 0
    value = 5 * sum(matches(task, tag) for tag in unit['selection_tags'])
    if method == 'state':
        value += 20 * sum(flag in state['flags'] for flag in unit['state_hints'])
    return value


def select(document, tokenizer, skill, task, history, budget, method):
    if method not in {'static', 'task', 'state'} or budget not in {128, 256, 512}:
        raise ValueError('unsupported method or budget')
    if not isinstance(task, str) or not task.strip():
        raise ValueError('task must be nonempty')
    flags = history.get('flags', [])
    completed = history.get('completed_rule_ids', [])
    if not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags) or len(flags) != len(set(flags)):
        raise ValueError('invalid state flags')
    if not isinstance(completed, list) or not all(isinstance(name, str) for name in completed) or len(completed) != len(set(completed)):
        raise ValueError('invalid completed rule IDs')
    state = {'flags': frozenset(flags), 'completed': frozenset(completed)}
    pool = {row['unit_id']: row for row in document['units'] if row['domain'] == skill}
    if not pool or not state['completed'] <= set(pool):
        raise ValueError('unknown skill or completed rule')

    def closure(name, pending, visiting):
        if name in state['completed'] or name in pending:
            return
        if name in visiting:
            raise ValueError('cycle')
        visiting.add(name)
        for edge in pool[name]['dependencies']:
            if edge['kind'] == 'hard_dependency' or (
                edge['kind'] == 'conditional_dependency' and edge['condition'] in state['flags']):
                closure(edge['unit_id'], pending, visiting)
        visiting.remove(name)
        pending.append(name)

    def cost(selected):
        rendered = [render(pool[name], state) for name in selected]
        item_costs = [len(tokenizer.encode(item, add_special_tokens=False)) for item in rendered]
        package = '\n\n'.join(rendered)
        total = len(tokenizer.encode(package, add_special_tokens=False))
        return package, item_costs, total

    ranked = sorted((row for row in pool.values() if row['unit_id'] not in state['completed']),
        key=lambda row: (-score(row, method, task, state), row['unit_id']))
    selected = []
    decisions = []
    for row in ranked:
        priority = score(row, method, task, state)
        if method != 'static' and priority <= 0:
            decisions.append({'unit_id': row['unit_id'], 'priority': priority,
                              'accepted': False, 'reason': 'no_task_or_state_match'})
            continue
        additions = []
        closure(row['unit_id'], additions, set())
        proposal = selected + [name for name in additions if name not in selected]
        package, item_costs, total = cost(proposal)
        fits = total <= budget and sum(item_costs) <= budget
        decisions.append({'unit_id': row['unit_id'], 'priority': priority,
                          'accepted': fits, 'proposal_tokens': total})
        if fits:
            selected = proposal
    package, item_costs, total = cost(selected)
    if total > budget or sum(item_costs) > budget:
        raise AssertionError('budget invariant')
    return {'method': method, 'skill': skill, 'task': task, 'history': history,
            'budget': budget, 'rule_ids': selected, 'rule_costs': dict(zip(selected, item_costs)),
            'sum_rule_costs': sum(item_costs), 'package_tokens': total,
            'package': package, 'decisions': decisions,
            'rule_sources': {name: pool[name]['source_claim'] for name in selected},
            'active_exceptions': {name: [path['condition'] for path in pool[name]['exception_paths']
                                        if path['condition'] in state['flags']] for name in selected},
            'evidence_level': 'engineering-only, unreviewed author rules, no model outcome'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('skill', choices=('debugging', 'verification', 'tdd', 'mcp'))
    parser.add_argument('task')
    parser.add_argument('budget', type=int, choices=(128, 256, 512))
    parser.add_argument('--method', choices=('static', 'task', 'state'), required=True)
    parser.add_argument('--state-json', default='{}')
    parser.add_argument('--allow-unreviewed-engineering', action='store_true')
    parser.add_argument('--tokenizer', default=DEFAULT_TOKENIZER)
    args = parser.parse_args()
    from transformers import AutoTokenizer
    document, source_hash = load_rules(args.allow_unreviewed_engineering)
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True, trust_remote_code=True)
    result = select(document, tokenizer, args.skill, args.task, json.loads(args.state_json),
                    args.budget, args.method)
    result['rule_manifest_sha256'] = source_hash
    result['tokenizer'] = args.tokenizer
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
