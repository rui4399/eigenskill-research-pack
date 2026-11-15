from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

COMPONENTS = {
    "evidence": "before proposing a fix, read the complete error and gather evidence.",
    "reproduce": "Reproduce the problem consistently when possible.",
    "recent_changes": "Check recent changes and trace the failing data flow.",
    "hypothesis": "State one hypothesis,",
    "minimal_test": "test it with the smallest change,",
    "verify": "and verify the result before continuing.",
}
RULES = ("Core procedure: " + " ".join(COMPONENTS.values()) +
         " Do not guess or apply symptom fixes before identifying a root cause.")
FORMAT = "(No Skill content. Use the same question and choose the best answer.)"
NEUTRAL = "Neutral reference sentence with no task-specific procedure. " * 8

def score(model: Any, tok: Any, prompt: str, options: dict[str,str], device: str, max_length: int) -> dict[str,float]:
    pref=tok(prompt,add_special_tokens=False,truncation=True,max_length=max_length-1)["input_ids"]
    out={}
    for label,text in options.items():
        ids=pref+tok(" "+text,add_special_tokens=False)["input_ids"][:max(1,max_length-len(pref))]
        x=torch.tensor([ids],dtype=torch.long,device=device)
        with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
        lp=torch.log_softmax(logits,dim=-1); n=len(ids)-len(pref)
        out[label]=float(lp[0,len(pref)-1:len(pref)-1+n].gather(1,x[0,len(pref):len(pref)+n,None]).squeeze(1).mean())
    return out

def prompt(task: dict[str,Any], ref: str) -> str:
    opts="\n".join(f"{k}. {v}" for k,v in task["options"].items())
    return "Choose exactly one best option.\n\nReference guidance:\n"+ref+"\n\nQuestion: "+task["rewrite"]+"\n\nOptions:\n"+opts+"\n\nReturn exactly one uppercase option letter."

def main() -> None:
    ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--tasks',required=True); ap.add_argument('--out',required=True); ap.add_argument('--max-length',type=int,default=512); a=ap.parse_args()
    device='cuda:0'; tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':device},local_files_only=True,attn_implementation='sdpa').eval()
    tasks=json.loads(Path(a.tasks).read_text(encoding='utf-8'))
    refs={'format-control':FORMAT,'rules-full':RULES,'structure-control':NEUTRAL}
    for name,component in COMPONENTS.items():
        refs['drop-'+name] = ("Core procedure: " + " ".join(v for k,v in COMPONENTS.items() if k!=name)
                              + " Do not guess or apply symptom fixes before identifying a root cause.")
    rows=[]
    for task in tasks:
        for condition,ref in refs.items():
            scores=score(model,tok,prompt(task,ref),task['options'],device,a.max_length)
            order=sorted(scores.items(),key=lambda x:x[1],reverse=True); pred=order[0][0]
            rows.append({'task_id':task['id'],'pair_id':task.get('pair_id'),'position_variant':task.get('position_variant'),'relation':task.get('relation'),'condition':condition,'gold':task['gold'],'prediction':pred,'correct':pred==task['gold'],'margin':float(order[0][1]-order[1][1]),'scores':scores})
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    out.with_suffix('.meta.json').write_text(json.dumps({'model':a.model,'tasks':len(tasks),'rows':len(rows),'dtype':'torch.bfloat16','quantized':False,'conditions':list(refs)},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'tasks':len(tasks),'rows':len(rows),'conditions':list(refs)},ensure_ascii=False))
if __name__=='__main__': main()
