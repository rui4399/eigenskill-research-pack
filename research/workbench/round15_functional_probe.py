from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import skill_interaction_probe as base

def read_skill(path, tok, n=256):
    text=Path(path).read_text(encoding='utf-8')
    ids=tok(text, add_special_tokens=False).input_ids[:n]
    return tok.decode(ids, skip_special_tokens=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model',required=True); p.add_argument('--debug',required=True); p.add_argument('--verify',required=True); p.add_argument('--brainstorm',required=True)
    p.add_argument('--out',required=True); p.add_argument('--limit',type=int,default=24); p.add_argument('--option-batch-size',type=int,default=4)
    a=p.parse_args()
    if not torch.cuda.is_available(): raise SystemExit('CUDA required')
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
    if any(x.dtype!=torch.bfloat16 or x.device.type!='cuda' for x in model.parameters()): raise SystemExit('unquantized BF16 CUDA check failed')
    skills={
      'systematic-debugging':read_skill(a.debug,tok),
      'verification-before-completion':read_skill(a.verify,tok),
      'brainstorming':read_skill(a.brainstorm,tok),
    }
    tasks=base.rebalance_answer_positions(base.TASKS)[:a.limit]
    rows=[]
    for t in tasks:
        if t['id'].startswith('plan_'): target='brainstorming'
        elif t['id'].startswith('debug_'): target='systematic-debugging'
        else: target='verification-before-completion'
        wrong=next(k for k in skills if k!=target)
        conditions=[('none','(No Skill reference.)'),('format-control','(No Skill content. Use the same question and choose the best answer.)'),('correct',skills[target]),('wrong',skills[wrong])]
        for condition,ref in conditions:
            prefix=(
              'You are answering a process decision question. Choose exactly one best option.\n\n'
              f'Reference guidance:\n{ref}\n\nQuestion: {t["question"]}\n\n'
              'Options:\n'
            )
            scores=base.score_options(model,tok,prefix,t['choices'],'cuda',max_length=1536,option_batch_size=a.option_batch_size)
            decision=base.decision_from_scores(scores,t['answer'])
            rows.append({'task_id':t['id'],'target_skill':target,'condition':condition,'prediction':decision['prediction'],'correct':decision['correct'],'margin':decision['margin'],'scores':scores})
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.with_suffix('.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
    summary={'model':a.model,'quantized':False,'dtype':'torch.bfloat16','n_tasks':len(tasks),'n_rows':len(rows),'conditions':['none','format-control','correct','wrong'],'metrics':['accuracy','margin'],'skill_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in skills.items()}}
    out.with_suffix('.summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
