import argparse, json, itertools, hashlib
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FORMAT='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE='List the observed facts and evidence. Choose the option that best describes the first evidence action.'

def read_ref(path,tok):
    ids=tok(Path(path).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)

def score(model,tok,text,labels,device):
    pref=tok(text,add_special_tokens=False,truncation=True,max_length=510)['input_ids']
    ids=[pref+tok(' '+k,add_special_tokens=False)['input_ids'] for k in labels]
    vals=[]; pos=len(pref)-1
    for i in range(0,len(ids),2):
        x=torch.tensor(ids[i:i+2],dtype=torch.long,device=device)
        with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
        lp=torch.log_softmax(logits,dim=-1); vals.extend(lp[:,pos,:].gather(1,x[:,len(pref):len(pref)+1]).squeeze(1).tolist())
        del logits,lp,x; torch.cuda.empty_cache()
    return {k:float(vals[i]) for i,k in enumerate(labels)}

ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--tasks',required=True); ap.add_argument('--full-skill',required=True); ap.add_argument('--wrong-skill',required=True); ap.add_argument('--out',required=True); ap.add_argument('--cyclic-only',action='store_true')
a=ap.parse_args(); device='cuda:0'; tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True); model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':device},local_files_only=True,attn_implementation='sdpa').eval()
all_tasks=json.loads(Path(a.tasks).read_text(encoding='utf-8')); tasks=[t for t in all_tasks if t.get('relation')=='relevant']
refs={'format-control':FORMAT,'full':read_ref(a.full_skill,tok),'wrong':read_ref(a.wrong_skill,tok)}; labels='ABCD'; perms=[tuple(labels[i:]+labels[:i]) for i in range(4)] if a.cyclic_only else list(itertools.permutations(labels)); rows=[]
for task in tasks:
    keys=list(task['options'].keys()); gold=task['gold']; gold_i=keys.index(gold)
    for cond,ref in refs.items():
        per=[]; mapped_scores={k:[] for k in keys}
        for perm in perms:
            opts='\n'.join(f'{perm[i]}. {task["options"][keys[i]]}' for i in range(4))
            text=f'Use this reference as guidance:\n{ref}\n\nTask: {task["rewrite"]}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:'
            sc=score(model,tok,text,labels,device); pred_label=max(sc,key=sc.get); pred_i=perm.index(pred_label); pred_key=keys[pred_i];
            for i,k in enumerate(keys): mapped_scores[k].append(sc[perm[i]])
            per.append({'perm':''.join(perm),'prediction_label':pred_label,'prediction_key':pred_key,'gold_key':gold,'correct':pred_key==gold,'scores':sc})
        mean={k:sum(v)/len(v) for k,v in mapped_scores.items()}; agg=max(mean,key=mean.get)
        rows.append({'task_id':task['id'],'pair_id':task.get('pair_id'),'condition':cond,'gold':gold,'aggregate_prediction':agg,'aggregate_correct':agg==gold,'aggregate_scores':mean,'permutation_results':per})
out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.with_suffix('.json').write_text(json.dumps({'model':a.model,'tasks':len(tasks),'conditions':list(refs),'permutations':[''.join(p) for p in perms],'rows':rows,'skill_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in refs.items() if k!='format-control'}},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'tasks':len(tasks),'rows':len(rows),'out':str(out.with_suffix('.json'))},ensure_ascii=False))
