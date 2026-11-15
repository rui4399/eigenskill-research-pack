import argparse, json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FORMAT = '(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE = 'List the observed facts and evidence. Choose the option that best describes the first evidence action.'

def read_ref(path, tok):
    ids = tok(Path(path).read_text(encoding='utf-8'), add_special_tokens=False).input_ids[:256]
    return tok.decode(ids, skip_special_tokens=True)

def build(task, ref, perm):
    keys = list(task['options'])
    opts = '\n'.join(f'{perm[i]}. {task["options"][keys[i]]}' for i in range(4))
    return f'Use this reference as guidance:\n{ref}\n\nTask: {task["rewrite"]}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:'

def capture(model, tok, text, layer, dev):
    enc = tok(text, add_special_tokens=False, return_tensors='pt').to(dev)
    with torch.inference_mode():
        out = model(**enc, output_hidden_states=True, use_cache=False)
    return out.hidden_states[layer][0, -1].float().detach()

def score(model, tok, text, layer, replacement, dev):
    prefix = tok(text, add_special_tokens=False, truncation=True, max_length=510).input_ids
    ids = [prefix + tok(' ' + key, add_special_tokens=False).input_ids for key in 'ABCD']
    x = torch.tensor(ids, dtype=torch.long, device=dev)
    module = model.model.layers[layer - 1]
    def hook(_module, _inputs, output):
        z = output[0] if isinstance(output, tuple) else output
        z = z.clone(); z[:, len(prefix) - 1, :] = replacement.to(z.device, z.dtype)
        return (z, *output[1:]) if isinstance(output, tuple) else z
    handle = module.register_forward_hook(hook) if replacement is not None else None
    try:
        with torch.inference_mode():
            logits = model(input_ids=x, use_cache=False).logits.float()
        lp = torch.log_softmax(logits, dim=-1)
        values = lp[:, len(prefix) - 1, :].gather(1, x[:, len(prefix):len(prefix) + 1]).squeeze(1).tolist()
    finally:
        if handle: handle.remove()
    return dict(zip('ABCD', map(float, values)))

ap = argparse.ArgumentParser()
ap.add_argument('--model', required=True); ap.add_argument('--tasks', required=True)
ap.add_argument('--full-skill', required=True); ap.add_argument('--wrong-skill', required=True)
ap.add_argument('--out', required=True); ap.add_argument('--layer', type=int, default=23); ap.add_argument('--limit', type=int, default=24)
a = ap.parse_args(); dev = 'cuda:0'
tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.bfloat16, device_map={'': dev}, local_files_only=True, attn_implementation='sdpa').eval()
tasks = json.loads(Path(a.tasks).read_text(encoding='utf-8'))[:a.limit]
perms = [tuple('ABCD'[i:] + 'ABCD'[:i]) for i in range(4)]
refs = {'format-control': FORMAT, 'full': read_ref(a.full_skill, tok), 'wrong': read_ref(a.wrong_skill, tok)}
rows = []
for i, target in enumerate(tasks):
    source = tasks[(i + 1) % len(tasks)]
    for perm in perms:
        target_text = {name: build(target, ref, perm) for name, ref in refs.items()}
        source_text = {name: build(source, ref, perm) for name, ref in refs.items()}
        h_format = capture(model, tok, target_text['format-control'], a.layer, dev)
        h_full_same = capture(model, tok, target_text['full'], a.layer, dev)
        h_full_cross = capture(model, tok, source_text['full'], a.layer, dev)
        h_wrong_cross = capture(model, tok, source_text['wrong'], a.layer, dev)
        delta = h_full_cross - h_format
        random_vec = torch.randn_like(h_format); random_vec = random_vec / random_vec.norm() * max(float(delta.norm()), 1e-8)
        reps = {'baseline': None, 'full_same_task': h_full_same, 'full_cross_task': h_full_cross, 'wrong_cross_task': h_wrong_cross, 'random_equal_norm': h_format + random_vec}
        keys = list(target['options'])
        for name, replacement in reps.items():
            scores = score(model, tok, target_text['format-control'], a.layer, replacement, dev)
            avg = [scores[perm[j]] for j in range(4)]
            prediction = keys[max(range(4), key=lambda j: avg[j])]
            rows.append({'target_id': target['id'], 'source_id': source['id'], 'target_pair': target.get('pair_id'), 'source_pair': source.get('pair_id'), 'intervention': name, 'prediction': prediction, 'gold': target['gold'], 'correct': prediction == target['gold'], 'scores': dict(zip(keys, avg))})
        del h_format, h_full_same, h_full_cross, h_wrong_cross, delta, random_vec
        torch.cuda.empty_cache()
out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
out.with_suffix('.meta.json').write_text(json.dumps({'model': a.model, 'tasks': len(tasks), 'rows': len(rows), 'layer': a.layer, 'permutations': [''.join(p) for p in perms], 'quantized': False, 'source_rule': 'next target task'}, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'tasks': len(tasks), 'rows': len(rows)}, ensure_ascii=False))
