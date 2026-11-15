import argparse,json
from pathlib import Path
import numpy as np, torch
def corr(x,y):
 x=np.asarray(x,float); y=np.asarray(y,float)
 return 0.0 if np.std(x)==0 or np.std(y)==0 else float(np.corrcoef(x,y)[0,1])
def pperm(x,y,n=5000,seed=7):
 x=np.asarray(x,float); y=np.asarray(y,float); obs=abs(corr(x,y)); rng=np.random.default_rng(seed); hit=0
 for _ in range(n): hit += abs(corr(x,rng.permutation(y)))>=obs-1e-12
 return (hit+1)/(n+1)
ap=argparse.ArgumentParser(); ap.add_argument('--jsonl',required=True); ap.add_argument('--hidden',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
rows=[json.loads(x) for x in Path(a.jsonl).read_text(encoding='utf-8').splitlines() if x.strip()]; h=torch.load(a.hidden,map_location='cpu',weights_only=True); by={(r['task_id'],r['condition']):r for r in rows}; tasks=sorted({r['task_id'] for r in rows}); layers=sorted(next(iter(h.values())).keys(),key=int); out={'n_tasks':len(tasks),'layers':layers,'metrics':{}}
for l in layers:
 fcos=[]; wcos=[]; fnorm=[]; wnorm=[]; sep=[]; df=[]; dw=[]
 for tid in tasks:
  hf=h[f'{tid}|format-control|stage1'][l].numpy(); ha=h[f'{tid}|full|stage1'][l].numpy(); hw=h[f'{tid}|wrong|stage1'][l].numpy(); d1=ha-hf; d2=hw-hf
  fcos.append(corr(hf,ha)); wcos.append(corr(hf,hw)); fnorm.append(float(np.linalg.norm(d1))); wnorm.append(float(np.linalg.norm(d2))); sep.append(float(np.linalg.norm(d1-d2))); df.append(int(by[(tid,'full')]['correct'])-int(by[(tid,'format-control')]['correct'])); dw.append(int(by[(tid,'wrong')]['correct'])-int(by[(tid,'format-control')]['correct']))
 m={}
 for name,x in [('full_cos_format',fcos),('wrong_cos_format',wcos),('full_delta_norm',fnorm),('wrong_delta_norm',wnorm),('delta_separation',sep)]: m[name]={'corr_full_gain':corr(x,df),'p_full_gain':pperm(x,df),'corr_wrong_gain':corr(x,dw),'p_wrong_gain':pperm(x,dw),'mean':float(np.mean(x)),'sd':float(np.std(x))}
 out['metrics'][l]=m
Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps({'tasks':len(tasks),'layers':layers,'out':a.out},ensure_ascii=False))
