import argparse,json
from pathlib import Path
import numpy as np, torch
def margin(r):
 v=sorted(r['aggregate_scores'].values(),reverse=True); return float(v[0]-v[1])
def corr(x,y): return 0.0 if np.std(x)==0 or np.std(y)==0 else float(np.corrcoef(x,y)[0,1])
def pred(Xtr,ytr,Xte):
 mu=Xtr.mean(0); sd=Xtr.std(0); sd[sd<1e-8]=1; A=np.c_[np.ones(len(Xtr)),(Xtr-mu)/sd]; B=np.c_[np.ones(len(Xte)),(Xte-mu)/sd]; return B@np.linalg.lstsq(A,ytr,rcond=None)[0]
ap=argparse.ArgumentParser(); ap.add_argument('--jsonl',required=True); ap.add_argument('--hidden',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
rows=[json.loads(x) for x in Path(a.jsonl).read_text(encoding='utf-8').splitlines() if x.strip()]; h=torch.load(a.hidden,map_location='cpu',weights_only=True); by={(r['task_id'],r['condition']):r for r in rows}; tasks=sorted({r['task_id'] for r in rows}); layers=sorted(next(iter(h.values())).keys(),key=int); pairs={t:by[(t,'format-control')]['pair_id'] for t in tasks}; out={'n_tasks':len(tasks),'models':{}}
for target in ['full','wrong']:
 y=[]; base=[]; feats={l:[] for l in layers}
 for t in tasks:
  rf=by[(t,'format-control')]; rt=by[(t,target)]; hf=h[f'{t}|format-control|stage1']; ht=h[f'{t}|{target}|stage1']; y.append(int(rt['correct'])-int(rf['correct'])); base.append([margin(rf)])
  for l in layers:
   f=hf[l].numpy(); q=ht[l].numpy(); feats[l].append([float(np.linalg.norm(q-f)),float(np.dot(f,q)/(np.linalg.norm(f)*np.linalg.norm(q)+1e-12))])
 result={}
 for l in layers:
  for name,X in [('baseline',np.array(base)),('baseline_hidden',np.c_[np.array(base),np.array(feats[l])])]:
   p=np.zeros(len(tasks))
   for i,t in enumerate(tasks):
    tr=np.array([j for j,u in enumerate(tasks) if pairs[u]!=pairs[t]]); p[i]=pred(X[tr],np.array(y)[tr],X[[i]])[0]
   result[f'{l}|{name}']={'corr':corr(p,y),'mae':float(np.mean(np.abs(p-np.array(y))))}
 out['models'][target]=result
Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({'tasks':len(tasks),'out':a.out},ensure_ascii=False))
