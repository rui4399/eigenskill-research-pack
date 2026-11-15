"""Cross-skill activation pilot on disjoint scenario groups; exploratory reused corpus."""
import json, hashlib
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'outputs'
data_path=OUT/'round36_externalized_tasks.json'
data=json.loads(data_path.read_text(encoding='utf-8'))
A='systematic-debugging'; B='verification-before-completion'
texts={A:Path('/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md'),B:Path('/mnt/c/Users/18042/.codex/skills/verification-before-completion/SKILL.md')}
tok=AutoTokenizer.from_pretrained('/home/rui/models/Qwen3.5-0.8B',local_files_only=True)
model=AutoModelForCausalLM.from_pretrained('/home/rui/models/Qwen3.5-0.8B',dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
layer=model.model.layers[22]; labels=torch.tensor([tok(' '+c,add_special_tokens=False).input_ids[0] for c in 'ABCD'],device='cuda:0')
assert all(len(tok(' '+c,add_special_tokens=False).input_ids)==1 for c in 'ABCD')
def truncate(p):
    ids=tok(p.read_text(encoding='utf-8'),add_special_tokens=False).input_ids[:256]
    return tok.decode(ids,skip_special_tokens=True)
refs={A:truncate(texts[A]),B:truncate(texts[B]),'format':'(No skill content; choose the best action from the facts in the task.)'}
groups={}
for skill in (A,B):
    g=sorted({x['group'] for x in data if x['skill_a']==skill})
    groups[skill]={'source':g[:5],'calibration':g[5:7],'test':g[7:]}
    assert len(groups[skill]['test'])>=4
def selected(skill,split):
    return [x for x in data if x['skill_a']==skill and x['group'] in groups[skill][split]]
def prompt(t,ref,rotation):
    answers=list(t['options'].values())
    options='\n'.join(f'{"ABCD"[i]}. {answers[(i+rotation)%4]}' for i in range(4))
    return f'Use this reference as guidance:\n{ref}\n\nTask: {t["task"]}\nOptions:\n{options}\nAnswer:'
def capture(text):
    ids=tok(text,add_special_tokens=False,return_tensors='pt').input_ids.to('cuda:0')
    saved=[]
    def hook(_m,_i,o):saved.append((o[0] if isinstance(o,tuple) else o)[0,-1].float().detach().clone())
    h=layer.register_forward_hook(hook)
    with torch.inference_mode():model(input_ids=ids,use_cache=False)
    h.remove();return saved[0],ids
def predict(ids,states):
    def hook(_m,_i,o):
        z=o[0] if isinstance(o,tuple) else o
        z=z.clone();z[:,-1]=states.to(z.dtype)
        return (z,*o[1:]) if isinstance(o,tuple) else z
    h=layer.register_forward_hook(hook)
    with torch.inference_mode(): logits=model(input_ids=ids.expand(len(states),-1),use_cache=False).logits[:,-1].float().index_select(-1,labels)
    h.remove();return logits.cpu().tolist()
dirs={}
for skill in (A,B):
    deltas=[]
    for t in selected(skill,'source'):
        for rot in range(4):
            h,_=capture(prompt(t,refs['format'],rot));hs,_=capture(prompt(t,refs[skill],rot));deltas.append(hs-h)
    dirs[skill]=torch.stack(deltas).mean(0)
common=(dirs[A]+dirs[B])/2
norms={s:float(d.norm()) for s,d in [(A,dirs[A]),(B,dirs[B]),('common',common)]}
units={s:d/d.norm() for s,d in [(A,dirs[A]),(B,dirs[B]),('common',common)]}
g=torch.Generator(device='cuda:0').manual_seed(15620261108)
random=torch.randn(100,dirs[A].numel(),device='cuda:0',generator=g);random/=random.norm(dim=1,keepdim=True)
def evaluate(t,rot,eps,with_random=False):
    h,ids=capture(prompt(t,refs['format'],rot));answers=list(t['options'].values());gold=t['options'][t['gold']]
    answer_rows=[answers[(i+rot)%4] for i in range(4)];gold_row=answer_rows.index(gold)
    conditions=['baseline',A,B,'common']; states=torch.stack([h]+[h+eps*h.norm()*units[c] for c in conditions[1:]])
    rows=[]
    for c,logits in zip(conditions,predict(ids,states)):
        p=int(np.argmax(logits));rows.append({'task_id':t['id'],'group':t['group'],'task_skill':t['skill_a'],'rotation':rot,'condition':c,'correct':int(p==gold_row),'prediction_row':p,'gold_row':gold_row,'logits':logits,'target_state_norm':float(h.norm()),'injection_norm':0 if c=='baseline' else float(eps*h.norm())})
    if with_random:
        for start in range(0,100,8):
            for j,logits in enumerate(predict(ids,h[None]+eps*h.norm()*random[start:start+8])):
                p=int(np.argmax(logits));rows.append({'task_id':t['id'],'group':t['group'],'task_skill':t['skill_a'],'rotation':rot,'condition':'random','random_index':start+j,'correct':int(p==gold_row),'prediction_row':p,'gold_row':gold_row,'logits':logits,'target_state_norm':float(h.norm()),'injection_norm':float(eps*h.norm())})
    return rows
grid=[.01,.03,.06,.10]
calibration={}
for eps in grid:
    rows=[]
    for skill in (A,B):
        for t in selected(skill,'calibration'):
            for rot in range(4):rows+=evaluate(t,rot,eps)
    gain=np.mean([r['correct'] for r in rows if r['condition']==r['task_skill']])-np.mean([r['correct'] for r in rows if r['condition']=='baseline'])
    calibration[str(eps)]=float(gain)
locked=min(grid,key=lambda e:(-calibration[str(e)],e))
meta={'model':'Qwen3.5-0.8B','dtype':'bf16','layer_index':22,'groups':groups,'source_counts':{s:len(selected(s,'source')) for s in (A,B)},'calibration_counts':{s:len(selected(s,'calibration')) for s in (A,B)},'test_counts':{s:len(selected(s,'test')) for s in (A,B)},'calibration':calibration,'locked_epsilon':locked,'raw_norms':norms,'random_seed':15620261108,'dataset_sha256':hashlib.sha256(data_path.read_bytes()).hexdigest(),'protocol':'true physical row rotation, semantic answer mapping, equal target-relative injection norm'}
(OUT/'round156_cross_skill_pilot.meta.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
with (OUT/'round156_cross_skill_pilot.jsonl').open('w',encoding='utf-8') as stream:
    for skill in (A,B):
        for t in selected(skill,'test'):
            for rot in range(4):
                for row in evaluate(t,rot,locked,True):stream.write(json.dumps(row)+'\n')
            stream.flush();print('done',t['id'],flush=True)
