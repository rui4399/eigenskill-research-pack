import json
from collections import defaultdict
from pathlib import Path

p = Path('experiments/eigenskill_real_skills/outputs/round106_qwen25_process_choice_all.jsonl')
g = defaultdict(lambda: defaultdict(list))
for line in p.read_text(encoding='utf-8').splitlines():
    r=json.loads(line); g[r['condition']][r['stage']].append(r)
for c in sorted(g):
    print(c, [(s, sum(int(x['correct']) for x in g[c][s]), len(g[c][s])) for s in (1,2,3)])
