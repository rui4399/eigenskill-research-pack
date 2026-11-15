import argparse,json,itertools
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
FORMAT='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE='List the observed facts and evidence. Choose the option that best describes the first evidence action.'
def read_ref(p,t):
 ids=t(Path(p).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]; return t.decode(ids,skip_special_tokens=True)
def build(t,ref,perm):
 keys=list(t['options']); opts='\n'.join(f'{perm[i]}. {t["options"][keys[i]]}' for i in range(4)); return f'Use this reference as guidance:\n{ref}\n\nTask: {t["rewrite"]}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:',keys
def capture(model,tok,text,layer,dev):
 enc=tok(text,add_special_tokens=False,return_tensors='pt').to(dev)
 with torch.inference_mode(): o=model(**enc,output_hidden_states=True,use_cache=False)
 return o.hidden_states[layer][0,-1].float().detach(),enc.input_ids.shape[1]-1
def score(model,tok,text,layer,pos,repl,dev):
 pref=tok(text,add_special_tokens=False,truncation=True,max_length=510).input_ids; ids=[pref+tok(' '+k,add_special_tokens=False).input_ids for k in 'ABCD']; x=torch.tensor(ids,dtype=torch.long,device=dev); mod=model.model.layers[layer-1]
 def hook(_m,_i,o):
  z=o[0] if isinstance(o,tuple) else o; z=z.clone(); z[:,min(pos,z.shape[1]-1),:]=repl.to(z.device,z.dtype); return (z,*o[1:]) if isinstance(o,tuple) else z
 h=mod.register_forward_hook(hook) if repl is not None else None
 try:
  with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
  lp=torch.log_softmax(logits,dim=-1); vals=lp[:,len(pref)-1,:].gather(1,x[:,len(pref):len(pref)+1]).squeeze(1).tolist()
 finally:
  if h: h.remove()
 return {k:float(vals[i]) for i,k in enumerate('ABCD')}
ap=argparse.ArgumentParser(); ap.add_argument('--model',required=True); ap.add_argument('--tasks',required=True); ap.add_argument('--full-skill',required=True); ap.add_argument('--wrong-skill',required=True); ap.add_argument('--out',required=True); ap.add_argument('--layer',type=int,default=23); a=ap.parse_args()
dev='cuda:0'; tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True); model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':dev},local_files_only=True,attn_implementation='sdpa').eval(); tasks=json.loads(Path(a.tasks).read_text(encoding='utf-8')); perms=[tuple('ABCD'[i:]+'ABCD'[:i]) for i in range(4)]; refs={'format-control':FORMAT,'full':read_ref(a.full_skill,tok),'wrong':read_ref(a.wrong_skill,tok)}; rows=[]
for ti,t in enumerate(tasks,1):
 keys=list(t['options']); gold=t['gold']; acc={n:{k:[] for k in ['baseline','full_source','wrong_source','random_equal_norm']} for n in refs}
 for perm in perms:
  texts={c:build(t,r,perm)[0] for c,r in refs.items()}; hf,p=capture(model,tok,texts['format-control'],a.layer,dev); hfull,_=capture(model,tok,texts['full'],a.layer,dev); hwrong,_=capture(model,tok,texts['wrong'],a.layer,dev); dw=hwrong-hf; rnd=torch.randn_like(hf); rnd=rnd/rnd.norm()*max(float(dw.norm()),1e-8); reps={'baseline':None,'full_source':hfull,'wrong_source':hwrong,'random_equal_norm':hf+rnd}
  for name,repl in reps.items():
   sc=score(model,tok,texts['format-control'],a.layer,p,repl,dev)
   for i,k in enumerate(keys): acc['format-control'][name].append(sc[perm[i]])
  del hf,hfull,hwrong,dw,rnd; torch.cuda.empty_cache()
 for name,vals in acc['format-control'].items():
  agg={k:sum(vals[i::4])/4 for i,k in enumerate(keys)}; pred=max(agg,key=agg.get); rows.append({'task_id':t['id'],'pair_id':t.get('pair_id'),'intervention':name,'prediction':pred,'gold':gold,'correct':pred==gold,'scores':agg})
out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8'); out.with_suffix('.meta.json').write_text(json.dumps({'model':a.model,'tasks':len(tasks),'rows':len(rows),'layer':a.layer,'permutations':[''.join(p) for p in perms],'quantized':False},ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({'tasks':len(tasks),'rows':len(rows)},ensure_ascii=False))
