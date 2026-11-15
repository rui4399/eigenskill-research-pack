"""Actual BF16 generation with deterministic, non-executing JSON contract checks."""
import argparse
import importlib
import hashlib
import json
import time
from pathlib import Path
import torch
import transformers
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
from round163_open_tasks import grade, freeze, SKILLS

def digest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--task-module', default='round163_open_tasks')
    p.add_argument('--cross-controls', action='store_true')
    a = p.parse_args()
    task_module = importlib.import_module(a.task_module)
    grade, freeze, SKILLS = task_module.grade, task_module.freeze, task_module.SKILLS
    from jsonschema import Draft202012Validator
    Draft202012Validator.check_schema({'type':'object'})
    torch.manual_seed(163)
    root = Path(__file__).resolve().parents[1]
    tasks_path = freeze(root)
    tasks = json.loads(tasks_path.read_text(encoding='utf-8'))
    out = Path(a.out)
    if out.exists():
        raise FileExistsError(out)
    tok = AutoTokenizer.from_pretrained(a.model, local_files_only=True)
    assert tok.chat_template
    config = AutoConfig.from_pretrained(a.model, local_files_only=True)
    capacity = getattr(getattr(config, 'text_config', config), 'max_position_embeddings')
    budget = min(capacity, 8192)
    plans = []
    for task in tasks:
        skill = (root / 'data/cross_family_skill_snapshots' / task['skill'] / 'SKILL.md').read_text(encoding='utf-8')
        conditions = [('none',''), ('correct_document',skill)]
        if a.cross_controls:
            conditions.insert(1, ('format', 'Respond as a JSON object. Follow the requested field names and value types. Do not include Markdown or additional commentary.'))
            for other in SKILLS:
                if other != task['skill']:
                    conditions.append(('alternative_'+other, (root / 'data/cross_family_skill_snapshots' / other / 'SKILL.md').read_text(encoding='utf-8')))
        for condition, reference in conditions:
            suffix = task['prompt'] + '\nReturn only valid JSON, with no Markdown fences or commentary.'
            user = ('Reference guidance:\n'+reference+'\n\n' if reference else '')+suffix
            prompt = tok.apply_chat_template([dict(role='user',content=user)], tokenize=False,
                add_generation_prompt=True, enable_thinking=False)
            encoded = tok(prompt, add_special_tokens=False, return_tensors='pt')
            n = encoded.input_ids.shape[1]
            if n+256 > budget:
                raise ValueError(f'Overflow before GPU load: {task["id"]}/{condition}: {n}+256>{budget}')
            assert suffix in prompt
            plans.append((task, condition, reference, suffix, prompt, encoded))
    model = AutoModelForCausalLM.from_pretrained(a.model, local_files_only=True,
        dtype=torch.bfloat16, device_map={'':'cuda:0'}, attn_implementation='sdpa').eval()
    torch.cuda.reset_peak_memory_stats()
    rows = []
    with out.open('x', encoding='utf-8') as f:
        for task,condition,reference,suffix,prompt,encoded in plans:
            start = time.monotonic()
            n = encoded.input_ids.shape[1]
            with torch.inference_mode():
                ids = model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},
                    do_sample=False,max_new_tokens=256,pad_token_id=tok.eos_token_id)[0,n:].tolist()
            output = tok.decode(ids, skip_special_tokens=True)
            eos = model.generation_config.eos_token_id
            ended = bool(ids and ids[-1] in (eos if isinstance(eos,list) else [eos]))
            row = dict(task_id=task['id'],skill=task['skill'],condition=condition,
                prompt=prompt,prompt_tokens=n,context_budget=budget,max_new_tokens=256,
                task_sha256=digest(suffix),reference_sha256=digest(reference),
                output=output,output_ids=ids,ended_with_eos=ended,
                exhausted=len(ids)>=256 and not ended,seconds=time.monotonic()-start,
                **grade(task,output))
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
            f.flush()
            rows.append(row)
            print(json.dumps({k:row[k] for k in ['task_id','condition','success','reason','exhausted']}),flush=True)
    meta = dict(model=a.model,dtype='bfloat16',quantized=False,rows=len(rows),
        seed=163,cross_controls=a.cross_controls,task_module=a.task_module,
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        grader_sha256=hashlib.sha256(Path(task_module.__file__).read_bytes()).hexdigest(),
        tasks_sha256=hashlib.sha256(tasks_path.read_bytes()).hexdigest(),
        template_sha256=digest(tok.chat_template),torch=torch.__version__,transformers=transformers.__version__,
        peak_allocated_bytes=torch.cuda.max_memory_allocated(),sample_role='development scorer pilot; not independent confirmation')
    out.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')

if __name__ == '__main__':
    main()
