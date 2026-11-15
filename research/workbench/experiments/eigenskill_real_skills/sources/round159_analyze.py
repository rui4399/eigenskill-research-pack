"""Summarize fixed-protocol R159 by semantic question, not option rotation."""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / 'outputs'
conditions = ['format-control', 'rules-only', 'full', 'wrong', 'length-control', 'structure-control']
summary = {}
for model in ['qwen3', 'qwen25', 'qwen35']:
    path = out / f'round159_{model}_fixed.jsonl'
    rows = [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()]
    by = defaultdict(dict)
    for r in rows:
        key = (r['pair_id'], r['task_id'])
        assert r['condition'] not in by[key]
        assert r['prompt_tokens'] + max(r['answer_tokens_scored'].values()) <= 1024
        assert r['question_and_options_retained'] and r['answer_instruction_retained']
        by[key][r['condition']] = r
    assert len(by) == 96 and all(set(x) == set(conditions) for x in by.values())
    pair_stats = defaultdict(lambda: defaultdict(list))
    for (pair, _), group in by.items():
        for c in conditions:
            pair_stats[pair][c].append(int(group[c]['correct']))
    assert len(pair_stats) == 24 and all(len(v[c]) == 4 for v in pair_stats.values() for c in conditions)
    pair_list = sorted(pair_stats)
    data = np.array([[np.mean(pair_stats[p][c]) for c in conditions] for p in pair_list])
    model_summary = {'n_semantic_questions': len(pair_list), 'n_position_variants': len(by), 'accuracy': {}, 'paired_differences_vs_format': {}}
    for j, c in enumerate(conditions):
        model_summary['accuracy'][c] = {'correct_variants': sum(int(r['correct']) for r in rows if r['condition'] == c), 'total_variants': 96, 'mean': float(data[:, j].mean()),
            'prompt_tokens_max': max(r['prompt_tokens'] for r in rows if r['condition'] == c), 'candidate_tokens_max': max(max(r['answer_tokens_scored'].values()) for r in rows if r['condition'] == c)}
    rng = np.random.default_rng(15920261108)
    draws = rng.integers(0, len(pair_list), size=(20000, len(pair_list)))
    for j, c in enumerate(conditions[1:], 1):
        d = data[:, j] - data[:, 0]
        boots = d[draws].mean(axis=1)
        model_summary['paired_differences_vs_format'][c] = {'mean': float(d.mean()), 'ci95_cluster_bootstrap': np.quantile(boots, [0.025, 0.975]).tolist()}
    summary[model] = model_summary
(out/'round159_fixed_analysis.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
