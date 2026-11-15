from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import skill_interaction_probe as base

def read(path, n):
    s=Path(path).read_text(encoding='utf-8')
    ids=TOKENIZER(s, add_special_tokens=False).input_ids[:n]
    return TOKENIZER.decode(ids, skip_special_tokens=True)

def run(model, tok, prompt, layer, max_new):
    messages=[{'role':'user','content':prompt}]
    b=tok.apply_chat_template(messages, return_tensors='pt', add_generation_prompt=True, return_dict=True, enable_thinking=False).to('cuda')
    with torch.inference_mode():
        g=model.generate(**b, do_sample=False, max_new_tokens=max_new, return_dict_in_generate=True)
    ids=g.sequences[0,b.input_ids.shape[1]:]
    answer=tok.decode(ids, skip_special_tokens=True)
    full=tok.apply_chat_template(messages+[{'role':'assistant','content':answer}], tokenize=True, return_tensors='pt').to('cuda')
    with torch.inference_mode():
        o=model(**full, output_hidden_states=True, use_cache=False)
    h=o.hidden_states[layer][0,-1].float().cpu()
    return answer,h

def main():
    global TOKENIZER
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True); p.add_argument('--debug',required=True); p.add_argument('--verify',required=True); p.add_argument('--brainstorm',required=True)
    p.add_argument('--out',required=True); p.add_argument('--limit',type=int,default=12); p.add_argument('--layer',type=int,default=14)
    a=p.parse_args()
    if not torch.cuda.is_available(): raise SystemExit('CUDA required')
    TOKENIZER=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
    if any(x.dtype!=torch.bfloat16 or x.device.type!='cuda' for x in model.parameters()): raise SystemExit('unquantized BF16 CUDA check failed')
    skills={'systematic-debugging':read(a.debug,256),'verification-before-completion':read(a.verify,256),'brainstorming':read(a.brainstorm,256)}
    tasks=[x for x in base.rebalance_answer_positions(base.TASKS) if x['id'].startswith(('plan_','debug_','verify_'))][:a.limit]
    rows=[]; hidden={}
    for t in tasks:
        if t['id'].startswith('debug_'): skill='systematic-debugging'
        elif t['id'].startswith('verify_'): skill='verification-before-completion'
        else: skill='brainstorming'
        wrong_pool=[k for k in skills if k != skill]
        wrong_skill=skills[wrong_pool[0]]
        conditions=[('none','(No reference skill.)'),('correct',skills[skill]),('wrong',wrong_skill),
                    ('format-control','(No skill content. Follow the three-stage output format exactly, and do not infer any domain-specific workflow from a reference.)')]
        for condition,context in conditions:
            transcript=[]
            for stage,instruction in enumerate(['List only the observed facts and evidence.','State the next diagnostic or verification action and the hypothesis it tests.','State what result would justify the conclusion and what remains unverified.'],1):
                prompt=f'Use this reference as guidance:\n{context}\n\nTask: {t["question"]}\nPrevious steps:\n{chr(10).join(transcript) or "(none)"}\n\nStage {stage}: {instruction}\nAnswer briefly with evidence.'
                ans,h=run(model,TOKENIZER,prompt,a.layer,48)
                transcript.append(f'Stage {stage}: {ans}')
                rows.append({'task_id':t['id'],'skill':skill,'condition':condition,'stage':stage,'answer':ans,'hidden_norm':float(h.norm())})
                hidden[f'{t["id"]}|{condition}|{stage}']=h
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.with_suffix('.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
    torch.save(hidden,out.with_suffix('.hidden.pt'))
    summary={'model':a.model,'quantized':False,'dtype':'torch.bfloat16','n_tasks':len(tasks),'n_rows':len(rows),'conditions':['none','correct','wrong','format-control'],'stages':[1,2,3],'layer':a.layer,'skill_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in skills.items()}}
    out.with_suffix('.summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
