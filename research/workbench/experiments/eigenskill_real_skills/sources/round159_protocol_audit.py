"""Tokenizer-only reconstruction of R81/R83/R84 and activation prompt completeness."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1]))
from run_round63_structure_control import read_ref, fit_length, structure_neutral_control, make_prompt

OUT = ROOT / 'outputs'
SKILL = '/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md'
ALT = '/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/verification-before-completion/SKILL.md'
MODELS = [('qwen25', '/home/rui/models/Qwen2.5-1.5B-Instruct'), ('qwen3', '/home/rui/models/Qwen3-0.6B'), ('qwen35', '/home/rui/models/Qwen3.5-0.8B')]
tasks = json.loads((OUT / 'round81_unseen_relevant_four_positions.json').read_text(encoding='utf-8'))
result = {}
for name, path in MODELS:
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    refs = {'format-control': '(No Skill content. Use the same question and choose the best answer.)', 'full': read_ref(SKILL, tok), 'wrong': read_ref(ALT, tok)}
    n = len(tok(refs['full'], add_special_tokens=False).input_ids)
    refs['length-control'] = fit_length('Neutral reference text. It contains no debugging rule, recommendation, or task-specific procedure.', tok, n)
    refs['structure-control'] = structure_neutral_control(refs['full'], tok, n)
    refs['rules-only'] = ('Core procedure: before proposing a fix, read the complete error and gather evidence. '
        'Reproduce the problem consistently when possible. Check recent changes and trace the failing data flow. '
        'State one hypothesis, test it with the smallest change, and verify the result before continuing. '
        'Do not guess or apply symptom fixes before identifying a root cause.')
    stats = defaultdict(lambda: {'n': 0, 'truncated_512': 0, 'options_retained_512': 0, 'instruction_retained_512': 0, 'max_required_tokens': 0, 'min_required_tokens': 999999})
    for task in tasks:
        for condition, ref in refs.items():
            text = make_prompt(task, ref)
            ids = tok(text, add_special_tokens=False).input_ids
            kept = ids[:511]
            decoded = tok.decode(kept, skip_special_tokens=True)
            answer = [len(tok(' ' + v, add_special_tokens=False).input_ids) for v in task['options'].values()]
            required = len(ids) + max(answer)
            s = stats[condition]
            s['n'] += 1
            s['truncated_512'] += len(ids) > 511
            s['options_retained_512'] += all(v in decoded for v in task['options'].values())
            s['instruction_retained_512'] += 'Return exactly one uppercase option letter.' in decoded
            s['max_required_tokens'] = max(s['max_required_tokens'], required)
            s['min_required_tokens'] = min(s['min_required_tokens'], required)
    result[name] = dict(stats)
    print(name, json.dumps(result[name]), flush=True)

# R155/R157 capture and steering score the next single label token. They do not
# truncate prompts in their executed scripts, so report actual prompt lengths.
tok = AutoTokenizer.from_pretrained(MODELS[-1][1], local_files_only=True)
sys.path.insert(0, str(ROOT / 'sources'))
import importlib.util
def load_functions(path, names):
    src = Path(path).read_text(encoding='utf-8')
    import ast
    tree = ast.parse(src)
    chosen = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    code = compile(ast.Module(body=chosen, type_ignores=[]), str(path), 'exec')
    scope = {'STAGE': 'List the observed facts and evidence. Choose the option that best describes the first evidence action.'}
    exec(code, scope)
    return scope
from pathlib import Path
f154 = load_functions(ROOT/'sources/round154_matched_null.py', {'prompt'})['prompt']
f156 = load_functions(ROOT/'sources/round156_cross_skill_pilot.py', {'prompt'})['prompt']
refs155 = {'format': '(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)',
           'full': tok.decode(tok(Path(SKILL).read_text(encoding='utf-8'), add_special_tokens=False).input_ids[:256], skip_special_tokens=True),
           'wrong': tok.decode(tok(Path(ALT).read_text(encoding='utf-8'), add_special_tokens=False).input_ids[:256], skip_special_tokens=True)}
def lengths(texts):
    return {'n': len(texts), 'min_prompt_tokens': min(map(len, texts)), 'max_prompt_tokens': max(map(len, texts)), 'over_510': sum(len(x)>510 for x in texts)}
result['r155'] = {}
for c, ref in refs155.items():
    xs = [tok(f154(t, ref, rot), add_special_tokens=False).input_ids for t in tasks for rot in range(4)]
    result['r155'][c] = lengths(xs)
data = json.loads((OUT/'round36_externalized_tasks.json').read_text(encoding='utf-8'))
result['r157'] = {}
for c, ref in refs155.items():
    xs = [tok(f156(t, ref, rot), add_special_tokens=False).input_ids for t in data for rot in range(4)]
    result['r157'][c] = lengths(xs)
(OUT/'round159_protocol_audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print('activation', json.dumps({'r155': result['r155'], 'r157': result['r157']}), flush=True)
