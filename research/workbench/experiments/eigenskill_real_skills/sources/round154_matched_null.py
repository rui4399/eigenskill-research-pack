"""Exploratory BF16 activation experiment; semantic questions are independent units."""
import argparse, json, hashlib, time
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

ROOT=Path(__file__).resolve().parents[1]
FORMAT='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
STAGE='List the observed facts and evidence. Choose the option that best describes the first evidence action.'
ap=argparse.ArgumentParser()
ap.add_argument('--model',default='/home/rui/models/Qwen3.5-0.8B')
ap.add_argument('--tasks',default=str(ROOT/'outputs/round81_unseen_relevant_four_positions.json'))
ap.add_argument('--full-skill',default='/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md')
ap.add_argument('--wrong-skill',default='/mnt/c/Users/18042/.codex/skills/verification-before-completion/SKILL.md')
ap.add_argument('--out',default=str(ROOT/'outputs/round154_matched_null.jsonl'))
ap.add_argument('--random-count',type=int,default=100)
ap.add_argument('--batch-size',type=int,default=8)
a=ap.parse_args()
torch.manual_seed(20261108)
tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
mod=model.model.layers[22]
candidate=[tok(' '+k,add_special_tokens=False).input_ids for k in 'ABCD']
assert all(len(x)==1 for x in candidate)
candidate=torch.tensor([x[0] for x in candidate],device='cuda:0')
tasks=json.loads(Path(a.tasks).read_text(encoding='utf-8'))
by_pair={}
for t in tasks: by_pair.setdefault(t['pair_id'],t)
pairs=list(by_pair)
assert len(pairs)==24
source=pairs[:12]; calibration=pairs[12:16]; target=pairs[16:]
def ref(path):
    ids=tok(Path(path).read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)
refs={'format':FORMAT,'full':ref(a.full_skill),'wrong':ref(a.wrong_skill)}
def prompt(t,reference,rotation):
    # Input uses ONE canonical semantic question; rotate physical option rows and relabel them.
    answers=list(t['options'].values())
    lines=[f'{"ABCD"[j]}. {answers[(j+rotation)%4]}' for j in range(4)]
    return f'Use this reference as guidance:\n{reference}\n\nTask: {t["rewrite"]}\nOptions:\n'+ '\n'.join(lines)+f'\n\nPrevious stage choices:\n(none)\n\nStage 1: {STAGE}\nAnswer:'
def capture(text):
    ids=tok(text,add_special_tokens=False,return_tensors='pt').input_ids.to('cuda:0')
    saved=[]
    def hook(_m,_i,o): saved.append((o[0] if isinstance(o,tuple) else o)[0,-1].float().detach().clone())
    h=mod.register_forward_hook(hook)
    with torch.inference_mode(): model(input_ids=ids,use_cache=False)
    h.remove()
    return saved[0],ids
def scores(ids,states):
    # Each row has identical input; batch only same-length interventions.
    x=ids.expand(len(states),-1)
    pos=ids.shape[1]-1
    def hook(_m,_i,o):
        z=o[0] if isinstance(o,tuple) else o
        z=z.clone(); z[:,pos,:]=states.to(z.dtype)
        return (z,*o[1:]) if isinstance(o,tuple) else z
    h=mod.register_forward_hook(hook)
    with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits[:,-1].float().index_select(-1,candidate)
    h.remove()
    return logits.cpu().tolist()
directions=[]
for pair in source:
    t=by_pair[pair]
    for rotation in range(4):
        f,_=capture(prompt(t,refs['format'],rotation)); u,_=capture(prompt(t,refs['full'],rotation)); w,_=capture(prompt(t,refs['wrong'],rotation))
        directions.append((u-f,w-f))
full=torch.stack([x for x,_ in directions]).mean(0); wrong=torch.stack([x for _,x in directions]).mean(0); specific=full-wrong
raw_norms={n:float(v.norm()) for n,v in [('full',full),('wrong',wrong),('specific',specific)]}
assert min(raw_norms.values())>1e-8
units={n:v/v.norm() for n,v in [('full',full),('wrong',wrong),('specific',specific)]}
g=torch.Generator(device='cuda:0').manual_seed(15420261108)
random=torch.randn((a.random_count,full.numel()),device='cuda:0',generator=g)
random=random/random.norm(dim=1,keepdim=True)
def evaluate_one(pair,rotation,epsilon,include_random=False):
    t=by_pair[pair]; baseline,ids=capture(prompt(t,refs['format'],rotation))
    gold_text=t['options'][t['gold']]
    answers=list(t['options'].values())
    answer_rows=[answers[(j+rotation)%4] for j in range(4)]
    assert gold_text in answer_rows
    states=torch.stack([baseline]+[baseline+epsilon*baseline.norm()*units[n] for n in ('full','wrong','specific')])
    result=[]
    for i,logits in enumerate(scores(ids,states)):
        result.append({'pair_id':pair,'rotation':rotation,'condition':['baseline','full','wrong','specific'][i], 'epsilon':epsilon,'gold_row':answer_rows.index(gold_text),'prediction_row':int(np.argmax(logits)),'correct':int(np.argmax(logits)==answer_rows.index(gold_text)),'logits':logits,'target_state_norm':float(baseline.norm()),'injected_norm':0 if i==0 else float(epsilon*baseline.norm())})
    if include_random:
        for start in range(0,a.random_count,a.batch_size):
            dirs=random[start:start+a.batch_size]
            rs=scores(ids,baseline[None,:]+epsilon*baseline.norm()*dirs)
            for j,logits in enumerate(rs):
                result.append({'pair_id':pair,'rotation':rotation,'condition':'random','random_index':start+j,'epsilon':epsilon,'gold_row':answer_rows.index(gold_text),'prediction_row':int(np.argmax(logits)),'correct':int(np.argmax(logits)==answer_rows.index(gold_text)),'logits':logits,'target_state_norm':float(baseline.norm()),'injected_norm':float(epsilon*baseline.norm())})
    return result
# Calibration uses held-out questions. Select smallest epsilon attaining maximal
# average gain of Full over baseline, based only on calibration questions.
grid=[0.01,0.03,0.06,0.10]
cal={}
for eps in grid:
    rows=[]
    for pair in calibration:
        for rotation in range(4): rows+=evaluate_one(pair,rotation,eps)
    base=np.mean([r['correct'] for r in rows if r['condition']=='baseline'])
    f=np.mean([r['correct'] for r in rows if r['condition']=='full'])
    cal[str(eps)]={'baseline':float(base),'full':float(f),'gain':float(f-base)}
locked=min(grid,key=lambda e:(-cal[str(e)]['gain'],e))
out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
manifest={'model':a.model,'dtype':'bfloat16','source_pairs':source,'calibration_pairs':calibration,'test_pairs':target,'calibration':cal,'locked_epsilon':locked,'raw_norms':raw_norms,'random_seed':15420261108,'random_count':a.random_count,'batch_size':a.batch_size,'row_rotation':'answers[(j+rotation)%4]','task_sha256':hashlib.sha256(Path(a.tasks).read_bytes()).hexdigest(),'timestamp':time.time()}
out.with_suffix('.meta.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
with out.open('w',encoding='utf-8') as stream:
    for pair in target:
        for rotation in range(4):
            for r in evaluate_one(pair,rotation,locked,True): stream.write(json.dumps(r)+'\n')
            stream.flush()
        print('completed',pair,flush=True)
print('DONE',out,flush=True)
