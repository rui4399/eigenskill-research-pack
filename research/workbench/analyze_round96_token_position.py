from __future__ import annotations

import argparse, json, random
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch

ap=argparse.ArgumentParser(); ap.add_argument('--hidden',required=True); ap.add_argument('--meta',required=True); ap.add_argument('--out',required=True); ap.add_argument('--permutations',type=int,default=2000); a=ap.parse_args()
h=torch.load(a.hidden,map_location='cpu',weights_only=True)
rows=[json.loads(x) for x in Path(a.meta).read_text(encoding='utf-8').splitlines() if x.strip()]
by={(r['task_id'],r['condition'],r['position']):r for r in rows}
groups=defaultdict(list)
for r in rows: groups[r['pair_id']].append(r['task_id'])
pairs=sorted(groups); positions=['reference_end','question_end','options_start']

def corr(x,y):
    x=np.asarray(x); y=np.asarray(y)
    if x.std()<1e-12 or y.std()<1e-12:return None
    return float(np.corrcoef(x,y)[0,1])

def loo(X,y):
    X=np.asarray(X); y=np.asarray(y); pred=[]
    for i in range(len(y)):
        tr=np.arange(len(y))!=i; mu=X[tr].mean(0); sd=X[tr].std(0); sd[sd<1e-8]=1
        z=(X[tr]-mu)/sd; zi=(X[i]-mu)/sd
        beta=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@y[tr])
        pred.append(float(zi@beta+y[tr].mean()))
    return corr(pred,y)

targets=[]
for p in pairs:
    ds=[]
    for tid in groups[p]:
        f=by[(tid,'format-control','question_end')]; r=by[(tid,'rules-only','question_end')]
        ds.append(float(r['correct'])-float(f['correct']))
    targets.append(np.mean(ds))

result={'pair_count':len(pairs),'positions':{},'permutations':a.permutations}
rng=random.Random(20261108)
features_cache={}
for pos in positions:
    features_cache[pos]={}
    for layer in range(25):
        X=[]
        for p in pairs:
            vals=[]
            for tid in groups[p]:
                vf=torch.tensor(h[f'{tid}|format-control'][str(layer)][pos])
                vr=torch.tensor(h[f'{tid}|rules-only'][str(layer)][pos])
                vals.append([float(torch.nn.functional.cosine_similarity(vr,vf,dim=0)),float((vr-vf).norm()),float(by[(tid,'format-control',pos)]['margin']),float(by[(tid,'rules-only',pos)]['margin'])])
            X.append(np.mean(vals,axis=0))
        features_cache[pos][layer]=np.asarray(X)
for pos in positions:
    observed=[]; records={}
    for layer in range(25):
        X=features_cache[pos][layer]; y=np.asarray(targets)
        allc=loo(X,y); hid=loo(X[:,:2],y); base=loo(X[:,2:3],y)
        records[str(layer)]={'all_features':allc,'hidden_only':hid,'baseline_margin':base}
        observed.append(allc if allc is not None else -1)
    obs=max(abs(x) for x in observed)
    null=[]
    for _ in range(a.permutations):
        yp=np.asarray(targets); rng.shuffle(yp); best=-1
        for layer in range(25):
            c=loo(features_cache[pos][layer],yp)
            if c is not None: best=max(best,abs(c))
        null.append(best)
    result['positions'][pos]={'layers':records,'observed_max_abs_corr':obs,'max_corr_permutation_p':(1+sum(x>=obs for x in null))/(1+len(null))}
Path(a.out).write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({p:{'max':v['observed_max_abs_corr'],'p':v['max_corr_permutation_p']} for p,v in result['positions'].items()},indent=2))
