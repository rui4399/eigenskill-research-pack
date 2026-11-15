import argparse, json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

FORMAT='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE='List the observed facts and evidence. Choose the option that best describes the first evidence action.'

def ref(path,tok):
    ids=tok(Path(path).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)

def build(task,reference,perm):
    keys=list(task['options']); opts='\n'.join(f'{perm[i]}. {task["options"][keys[i]]}' for i in range(4))
    return f'Use this reference as guidance:\n{reference}\n\nTask: {task["rewrite"]}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:'

def capture(model,tok,text,layer,dev):
    enc=tok(text,add_special_tokens=False,return_tensors='pt').to(dev)
    with torch.inference_mode(): out=model(**enc,output_hidden_states=True,use_cache=False)
    return out.hidden_states[layer][0,-1].float().detach()

def score(model,tok,text,layer,replacement,dev):
    prefix=tok(text,add_special_tokens=False,truncation=True,max_length=510).input_ids
    ids=[prefix+tok(' '+k,add_special_tokens=False).input_ids for k in 'ABCD']; x=torch.tensor(ids,dtype=torch.long,device=dev); mod=model.model.layers[layer-1]
    def hook(_m,_i,o):
        z=o[0] if isinstance(o,tuple) else o; z=z.clone(); z[:,len(prefix)-1,:]=replacement.to(z.device,z.dtype)
        return (z,*o[1:]) if isinstance(o,tuple) else z
    h=mod.register_forward_hook(hook) if replacement is not None else None
    try:
        with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
        lp=torch.log_softmax(logits,dim=-1); vals=lp[:,len(prefix)-1,:].gather(1,x[:,len(prefix):len(prefix)+1]).squeeze(1).tolist()
    finally:
        if h: h.remove()
    return dict(zip('ABCD',map(float,vals)))

ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--tasks',required=True); ap.add_argument('--full-skill',required=True); ap.add_argument('--wrong-skill',required=True); ap.add_argument('--out',required=True); ap.add_argument('--layer',type=int,default=23); ap.add_argument('--source-pairs',type=int,default=12); ap.add_argument('--target-pairs',type=int,default=12); ap.add_argument('--random-count',type=int,default=100); a=ap.parse_args()
dev='cuda:0'; tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True); model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':dev},local_files_only=True,attn_implementation='sdpa').eval(); tasks=json.loads(Path(a.tasks).read_text(encoding='utf-8'))
pairs=[]
for t in tasks:
    if t.get('pair_id') not in pairs: pairs.append(t.get('pair_id'))
source_ids=set(pairs[:a.source_pairs]); target_pair_list=pairs[a.source_pairs:a.source_pairs+a.target_pairs]; target_ids=set(target_pair_list); source=[t for t in tasks if t.get('pair_id') in source_ids]; target_variant={pair:f'shift-{i%4}' for i,pair in enumerate(target_pair_list)}; target=[t for t in tasks if t.get('pair_id') in target_ids and t.get('position_variant')==target_variant.get(t.get('pair_id'))]
refs={'format':FORMAT,'full':ref(a.full_skill,tok),'wrong':ref(a.wrong_skill,tok)}; perms=[tuple('ABCD'[i:]+'ABCD'[:i]) for i in range(4)]; rows=[]; norms=[]
for pi,perm in enumerate(perms):
    fd_parts=[]; wd_parts=[]
    for t in source:
        texts={n:build(t,r,perm) for n,r in refs.items()}; hf=capture(model,tok,texts['format'],a.layer,dev); hu=capture(model,tok,texts['full'],a.layer,dev); hw=capture(model,tok,texts['wrong'],a.layer,dev); fd_parts.append(hu-hf); wd_parts.append(hw-hf)
    fd=torch.stack(fd_parts).mean(0); wd=torch.stack(wd_parts).mean(0); sd=fd-wd; nf=float(fd.norm()); nw=float(wd.norm()); ns=float(sd.norm()); norms.append({'permutation':''.join(perm),'full_norm':nf,'wrong_norm':nw,'specific_norm':ns})
    wrong_unit=wd/max(nw,1e-8)*nf; specific_unit=sd/max(ns,1e-8)*nf
    generator=torch.Generator(device=dev); generator.manual_seed(20261108+pi)
    randoms=[]
    for _ in range(a.random_count):
        rv=torch.randn(fd.shape,device=dev,generator=generator); randoms.append(rv/rv.norm()*nf)
    for t in target:
        text=build(t,refs['format'],perm); hf=capture(model,tok,text,a.layer,dev); keys=list(t['options'])
        reps={'baseline':None,'full_raw':hf+fd,'wrong_raw':hf+wd,'specific_raw':hf+sd,'wrong_unit_full_norm':hf+wrong_unit,'specific_unit_full_norm':hf+specific_unit}
        for name,repl in reps.items():
            vals=score(model,tok,text,a.layer,repl,dev); ordered=[vals[perm[i]] for i in range(4)]; pred=keys[max(range(4),key=lambda i:ordered[i])]; rows.append({'target_id':t['id'],'pair_id':t.get('pair_id'),'permutation':''.join(perm),'intervention':name,'random_index':None,'prediction':pred,'gold':t['gold'],'correct':pred==t['gold'],'scores':dict(zip(keys,ordered))})
        for ri,rv in enumerate(randoms):
            vals=score(model,tok,text,a.layer,hf+rv,dev); ordered=[vals[perm[i]] for i in range(4)]; pred=keys[max(range(4),key=lambda i:ordered[i])]; rows.append({'target_id':t['id'],'pair_id':t.get('pair_id'),'permutation':''.join(perm),'intervention':'random_unit_full_norm','random_index':ri,'prediction':pred,'gold':t['gold'],'correct':pred==t['gold'],'scores':dict(zip(keys,ordered))})
    del fd,wd,sd,wrong_unit,specific_unit; torch.cuda.empty_cache()
out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8'); out.with_suffix('.meta.json').write_text(json.dumps({'model':a.model,'source_tasks':len(source),'target_tasks':len(target),'source_pairs':sorted(source_ids),'target_pairs':sorted(target_ids),'target_variant_rule':target_variant,'layer':a.layer,'random_count':a.random_count,'norms':norms,'quantized':False},ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({'source_tasks':len(source),'target_tasks':len(target),'rows':len(rows),'random_count':a.random_count,'target_variant_rule':target_variant},ensure_ascii=False))
