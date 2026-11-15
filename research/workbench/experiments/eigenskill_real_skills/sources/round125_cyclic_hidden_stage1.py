import argparse, json, hashlib, itertools
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FORMAT='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE='List the observed facts and evidence. Choose the option that best describes the first evidence action.'

def read_ref(path,tok):
    ids=tok(Path(path).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--tasks',required=True); ap.add_argument('--full-skill',required=True); ap.add_argument('--wrong-skill',required=True); ap.add_argument('--out',required=True); ap.add_argument('--layers',default='6,11,17,23'); a=ap.parse_args()
    device='cuda:0'; tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True); model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':device},local_files_only=True,attn_implementation='sdpa').eval()
    tasks=[t for t in json.loads(Path(a.tasks).read_text(encoding='utf-8')) if t.get('relation')=='relevant']; labels='ABCD'; perms=[tuple(labels[i:]+labels[:i]) for i in range(4)]; layers=[int(x) for x in a.layers.split(',') if x]
    refs={'format-control':FORMAT,'full':read_ref(a.full_skill,tok),'wrong':read_ref(a.wrong_skill,tok)}; rows=[]; hidden={}
    for ti,task in enumerate(tasks,1):
        keys=list(task['options'].keys()); gold=task['gold']; mapped={c:{k:[] for k in keys} for c in refs}; hs={c:{l:[] for l in layers} for c in refs}
        per_rows={c:[] for c in refs}
        for cond,ref in refs.items():
            for perm in perms:
                opts='\n'.join(f'{perm[i]}. {task["options"][keys[i]]}' for i in range(4))
                text=f'Use this reference as guidance:\n{ref}\n\nTask: {task["rewrite"]}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:'
                pref=tok(text,add_special_tokens=False,truncation=True,max_length=510)['input_ids']; ids=[pref+tok(' '+k,add_special_tokens=False)['input_ids'] for k in labels]; vals=[]
                for j in range(0,4,2):
                    x=torch.tensor(ids[j:j+2],dtype=torch.long,device=device)
                    with torch.inference_mode(): outm=model(input_ids=x,output_hidden_states=True,use_cache=False)
                    lp=torch.log_softmax(outm.logits.float(),dim=-1); pos=len(pref)-1; vals.extend(lp[:,pos,:].gather(1,x[:,len(pref):len(pref)+1]).squeeze(1).tolist())
                    for l in layers: hs[cond][l].append(outm.hidden_states[l][0,pos].float().cpu())
                    del outm,lp,x; torch.cuda.empty_cache()
                sc={k:float(vals[i]) for i,k in enumerate(labels)}; pred_label=max(sc,key=sc.get); pred_key=keys[perm.index(pred_label)]
                for i,k in enumerate(keys): mapped[cond][k].append(sc[perm[i]])
                per_rows[cond].append({'perm':''.join(perm),'prediction':pred_key,'correct':pred_key==gold,'scores':sc})
        for cond in refs:
            mean={k:sum(v)/len(v) for k,v in mapped[cond].items()}; pred=max(mean,key=mean.get); key=f'{task["id"]}|{cond}|stage1'; hidden[key]={str(l):torch.stack(hs[cond][l]).mean(0) for l in layers}
            rows.append({'task_id':task['id'],'pair_id':task.get('pair_id'),'condition':cond,'gold':gold,'prediction':pred,'correct':pred==gold,'aggregate_scores':mean,'permutation_results':per_rows[cond]})
        if ti%8==0: print(json.dumps({'processed_tasks':ti,'total':len(tasks)},ensure_ascii=False),flush=True)
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.with_suffix('.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8'); torch.save(hidden,out.with_suffix('.hidden.pt')); out.with_suffix('.meta.json').write_text(json.dumps({'model':a.model,'tasks':len(tasks),'rows':len(rows),'layers':layers,'permutations':[''.join(p) for p in perms],'dtype':'torch.bfloat16','quantized':False,'skill_sha256':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in refs.items() if k!='format-control'}},ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({'tasks':len(tasks),'rows':len(rows),'hidden_keys':len(hidden)},ensure_ascii=False))
if __name__=='__main__': main()
