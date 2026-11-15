from __future__ import annotations
import argparse, json, hashlib
from pathlib import Path
from typing import Any
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FORMAT="(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)"
STAGE_TEXT={1:"List the observed facts and evidence. Choose the option that best describes the first evidence action.",2:"State the next diagnostic or verification action. Choose the option that best tests the current hypothesis.",3:"State what result should be verified before completion. Choose the best final action."}

def read_ref(path,tok):
    ids=tok(Path(path).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)
def prompt(task,ref,stage,previous):
    opts="\n".join(f"{k}. {v}" for k,v in task['options'].items())
    prev="\n".join(f"Stage {i} choice: {x}" for i,x in enumerate(previous,1)) or "(none)"
    return (f"Use this reference as guidance:\n{ref}\n\nTask: {task['rewrite']}\nOptions:\n{opts}\n\nPrevious stage choices:\n{prev}\n\nStage {stage}: {STAGE_TEXT[stage]}\nAnswer:")
def score(model,tok,text,options,device,maxlen):
    pref=tok(text,add_special_tokens=False,truncation=True,max_length=maxlen-2)['input_ids']; out={}
    for k in options:
        ids=pref+tok(' '+k,add_special_tokens=False)['input_ids']
        x=torch.tensor([ids],dtype=torch.long,device=device)
        with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
        lp=torch.log_softmax(logits,dim=-1); n=len(ids)-len(pref)
        out[k]=float(lp[0,len(pref)-1:len(pref)-1+n].gather(1,x[0,len(pref):len(pref)+n,None]).mean())
    return out,pref
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--model',required=True);ap.add_argument('--tasks',required=True);ap.add_argument('--full-skill',required=True);ap.add_argument('--wrong-skill',required=True);ap.add_argument('--out',required=True);ap.add_argument('--max-length',type=int,default=512);ap.add_argument('--layers',default='6,11,17,23');ap.add_argument('--all-positions',action='store_true');ap.add_argument('--no-hidden',action='store_true');a=ap.parse_args()
    device='cuda:0';tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True);model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':device},local_files_only=True,attn_implementation='sdpa').eval()
    tasks=[t for t in json.loads(Path(a.tasks).read_text(encoding='utf-8')) if t.get('relation')=='relevant' and (a.all_positions or str(t.get('position_variant','')).endswith('0'))]
    refs={'format-control':FORMAT,'full':read_ref(a.full_skill,tok),'wrong':read_ref(a.wrong_skill,tok)};layers=[int(x) for x in a.layers.split(',') if x]
    rows=[]; hidden={}
    for task in tasks:
        for cond,ref in refs.items():
            previous=[]
            for stage in (1,2,3):
                text=prompt(task,ref,stage,previous); scores,pref=score(model,tok,text,task['options'],device,a.max_length); pred=max(scores,key=scores.get); previous.append(pred)
                if not a.no_hidden:
                    enc=tok(text,add_special_tokens=False,return_tensors='pt').to(device)
                    with torch.inference_mode(): out=model(**enc,output_hidden_states=True,use_cache=False)
                    key=f"{task['id']}|{cond}|stage{stage}";hidden[key]={str(l):out.hidden_states[l][0,-1].float().cpu() for l in layers}
                order=sorted(scores.values(),reverse=True);rows.append({'task_id':task['id'],'pair_id':task.get('pair_id'),'condition':cond,'stage':stage,'prediction':pred,'gold':task['gold'],'correct':pred==task['gold'],'margin':float(order[0]-order[1]),'scores':scores,'previous':previous[:-1]})
                if not a.no_hidden: del out,enc
                torch.cuda.empty_cache()
    out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.with_suffix('.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8');torch.save(hidden,out.with_suffix('.hidden.pt'))
    out.with_suffix('.meta.json').write_text(json.dumps({'model':a.model,'tasks':len(tasks),'rows':len(rows),'conditions':list(refs),'stages':[1,2,3],'layers':layers,'dtype':'torch.bfloat16','quantized':False,'skill_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in refs.items() if k!='format-control'}},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'tasks':len(tasks),'rows':len(rows),'hidden_keys':len(hidden)},ensure_ascii=False))
if __name__=='__main__':main()
