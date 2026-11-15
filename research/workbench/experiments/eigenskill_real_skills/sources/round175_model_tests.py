"""Frozen development protocol: raw Python or one complete Python fence."""
import ast, hashlib, json, re
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoConfig
from round175_test_generation import CASES, ROOT, grade

def extract(raw):
    match=re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*',raw,re.S)
    source=match.group(1) if match else raw
    tree=ast.parse(source)
    # Reject I/O, imports, introspection and dynamic evaluation before execution.
    forbidden={'open','eval','exec','compile','getattr','setattr','globals','locals','vars','dir','__import__','print','input','help','breakpoint'}
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.Attribute)):
            raise ValueError('imports and attribute access forbidden in this development protocol')
        if isinstance(node,ast.Name) and (node.id in forbidden or node.id.startswith('__')):
            raise ValueError('forbidden name: '+node.id)
    return source

def main():
    out=ROOT/'outputs'/'round175_qwen25_test_generation.jsonl'
    if out.exists():raise FileExistsError(out)
    path='/home/rui/models/Qwen2.5-1.5B-Instruct'
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    cap=min(8192,AutoConfig.from_pretrained(path,local_files_only=True).max_position_embeddings)
    model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    snap=ROOT/'data'/'cross_family_skill_snapshots'
    conditions={'none':'','structure':'Organize tests clearly. Return a complete check(fn) function.',
        'property':(snap/'property-based-testing'/'SKILL.md').read_text(),
        'alternative':(snap/'verification-before-completion'/'SKILL.md').read_text()}
    protocol='Return only Python source or one complete ```python fenced block. Define check(fn). Use builtins only, no imports, attribute access, printing, filesystem, introspection or dynamic execution. Use assertions and call fn directly. '
    with out.open('x') as f:
        for name,case in CASES.items():
            for condition,reference in conditions.items():
                user=protocol+'\nReference instructions:\n'+reference+'\nTask:\n'+case['task']
                prompt=tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)
                encoded=tok(prompt,add_special_tokens=False,return_tensors='pt');n=encoded.input_ids.shape[1]
                if n+768>cap:raise ValueError('complete input exceeds budget')
                with torch.inference_mode():
                    ids=model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},max_new_tokens=768,do_sample=False,pad_token_id=tok.eos_token_id)[0,n:].tolist()
                raw=tok.decode(ids,skip_special_tokens=True);result=None;error=None;source=None
                try:source=extract(raw);result=grade(case,source)
                except (SyntaxError,ValueError) as exc:error=str(exc)
                row=dict(task=name,condition=condition,model=path,dtype='bfloat16',quantized=False,prompt=prompt,prompt_tokens=n,context_budget=cap,max_new_tokens=768,output_ids=ids,raw_output=raw,submission=source,protocol_error=error,result=result,success=bool(result and result['success']),budget_reached=len(ids)>=768,reference_sha256=hashlib.sha256(reference.encode()).hexdigest())
                f.write(json.dumps(row)+'\n');f.flush()
                print(json.dumps({k:row[k] for k in ('task','condition','success','protocol_error','prompt_tokens','budget_reached')}),flush=True)
    out.with_suffix('.meta.json').write_text(json.dumps(dict(runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),scope='two authored development tasks, four conditions; no independent efficacy claim; static restrictions not security certification'),indent=2))

if __name__=='__main__':main()
