"""Protocol calibration on historical tasks; never an independent replication."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model', required=True)
    p.add_argument('--pairs', type=int, default=4)
    p.add_argument('--out', required=True)
    p.add_argument('--max-new-tokens', type=int, default=64)
    a = p.parse_args()
    if a.max_new_tokens < 1:
        raise ValueError('Positive generation budget required')
    root = Path(__file__).resolve().parents[1]
    skillroot = root / 'data/cross_family_skill_snapshots'
    paths = {name: skillroot / name / 'SKILL.md' for name in
             ['systematic-debugging', 'verification-before-completion']}
    texts = {name: path.read_text(encoding='utf-8') for name, path in paths.items()}
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    if not tok.chat_template:
        raise ValueError('Official chat template required')
    refs = {
        'none': '',
        'format': '(No additional reference guidance.)',
        'rules': 'Gather evidence, reproduce the fault, trace the failing data flow, test one root-cause hypothesis with a minimal change, and verify the result.',
        'full_document': texts['systematic-debugging'],
        'alternative_document': texts['verification-before-completion'],
    }
    target = len(tok.encode(refs['full_document'], add_special_tokens=False))
    neutral = 'This reference paragraph describes a neutral document section without a decision rule.\n'
    ids = tok.encode(neutral * (target + 1), add_special_tokens=False)[:target]
    refs['length_control'] = tok.decode(ids)
    refs['structure_control'] = '\n'.join(
        ('# Neutral section' if line.lstrip().startswith('#') else
         '- Neutral reference item.' if line.lstrip().startswith(('-', '*')) else
         'Neutral reference content.' if line.strip() else '')
        for line in refs['full_document'].splitlines())
    tasks = json.loads((root / 'outputs/round48_independent_holdout_four_positions.json').read_text(encoding='utf-8'))
    pairs = list(dict.fromkeys(t['pair_id'] for t in tasks))[:a.pairs]
    tasks = [t for t in tasks if t['pair_id'] in pairs]
    # Validate physical rotations and semantic answer identity before loading weights.
    for pair in pairs:
        group = [t for t in tasks if t['pair_id'] == pair]
        assert len(group) == 4 and len({t['gold'] for t in group}) == 4
        assert len({t['options'][t['gold']] for t in group}) == 1
        assert all(set(t['options']) == set('ABCD') for t in group)
        assert len({tuple(t['options'][k] for k in 'ABCD') for t in group}) == 4
    model = AutoModelForCausalLM.from_pretrained(a.model, local_files_only=True,
        dtype=torch.bfloat16, device_map={'': 'cuda:0'}, attn_implementation='sdpa').eval()
    config = getattr(model.config, 'text_config', model.config)
    capacity = getattr(config, 'max_position_embeddings', None)
    if not isinstance(capacity, int):
        raise ValueError('Model context capacity not available')
    budget = min(capacity, 8192)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    rows = []
    torch.cuda.reset_peak_memory_stats()
    with out.open('x', encoding='utf-8') as stream:
        for task in tasks:
            suffix = 'Question: ' + task['rewrite'] + '\nOptions:\n' + '\n'.join(
                f'{k}. {task["options"][k]}' for k in 'ABCD') + '\nReturn exactly one uppercase option letter, A, B, C, or D, and nothing else.'
            for condition, ref in refs.items():
                user = ('Reference guidance:\n' + ref + '\n\n' if ref else '') + suffix
                prompt = tok.apply_chat_template([{'role':'user', 'content':user}],
                    tokenize=False, add_generation_prompt=True, enable_thinking=False)
                assert suffix in prompt
                encoded = tok(prompt, add_special_tokens=False, return_tensors='pt')
                n = encoded.input_ids.shape[1]
                labels = {k: tok.encode(k, add_special_tokens=False) for k in 'ABCD'}
                if n + max(a.max_new_tokens, max(map(len, labels.values()))) > budget:
                    raise ValueError(f'Complete prompt plus generation exceeds budget: {n}, {budget}')
                with torch.inference_mode():
                    generated = model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},
                        do_sample=False, max_new_tokens=a.max_new_tokens, pad_token_id=tok.eos_token_id,
                        use_cache=True)
                new_ids = generated[0, n:].tolist()
                output = tok.decode(new_ids, skip_special_tokens=True)
                parsed = re.fullmatch(r'\s*([ABCD])\s*', output)
                prediction = parsed.group(1) if parsed else None
                leading = re.match(r'^\s*([ABCD])(?:\s|[.)]|$)', output)
                answer_prediction = leading.group(1) if leading else None
                eos = model.generation_config.eos_token_id
                eos_ids = set(eos if isinstance(eos, list) else [eos])
                ended = bool(new_ids and new_ids[-1] in eos_ids)
                row = dict(task_id=task['id'], pair_id=task['pair_id'],
                    condition=condition, gold=task['gold'], prediction=prediction,
                    parseable=parsed is not None, correct=prediction == task['gold'],
                    answer_prediction=answer_prediction, answer_correct=answer_prediction == task['gold'],
                    ended_with_eos=ended,
                    generation_budget_exhausted=len(new_ids) >= a.max_new_tokens and not ended,
                    max_new_tokens=a.max_new_tokens,
                    prompt_tokens=n, label_token_ids=labels, generation_token_ids=new_ids,
                    context_budget=budget, model_context_capacity=capacity,
                    reference_tokens=len(tok.encode(ref, add_special_tokens=False)),
                    reference_sha256=sha(ref), task_suffix_sha256=sha(suffix),
                    prompt=prompt, output=output, task_complete=True)
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
                stream.flush()
                rows.append(row)
    meta = dict(model=a.model, dtype='bfloat16', quantized=False,
        sample_role='historical-task protocol calibration only', semantic_tasks=len(pairs),
        rows=len(rows), chat_template_sha256=sha(tok.chat_template), enable_thinking=False,
        max_new_tokens=a.max_new_tokens,
        skill_sources={k:dict(path=str(paths[k]), sha256=sha(v)) for k,v in texts.items()},
        peak_allocated_bytes=torch.cuda.max_memory_allocated(),
        results={c:dict(n=sum(r['condition']==c for r in rows),
            correct=sum(r['correct'] for r in rows if r['condition']==c),
            parseable=sum(r['parseable'] for r in rows if r['condition']==c)) for c in refs})
    out.with_suffix('.meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(json.dumps(meta))


if __name__ == '__main__':
    main()
