import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch


p = argparse.ArgumentParser()
p.add_argument("--hidden", required=True)
p.add_argument("--meta", required=True)
p.add_argument("--out", required=True)
p.add_argument("--permutations", type=int, default=5000)
p.add_argument("--seed", type=int, default=20261108)
a = p.parse_args()

h = torch.load(a.hidden, map_location="cpu", weights_only=True)
rows = [json.loads(x) for x in Path(a.meta).read_text(encoding="utf-8").splitlines() if x.strip()]
by = {r["key"]: r for r in rows}
groups = defaultdict(list)
for r in rows:
    groups[r["pair_id"]].append(r)
pairs = sorted(groups)
conditions = ["format-control", "rules-only"]

def features(layer, pair):
    vals = []
    for r in groups[pair]:
        tid = r["task_id"]
        vf = h[f"{tid}|format-control"][str(layer)].float()
        vr = h[f"{tid}|rules-only"][str(layer)].float()
        cos = float(torch.nn.functional.cosine_similarity(vr, vf, dim=0))
        norm = float((vr - vf).norm())
        fmt = by[f"{tid}|format-control"]
        rule = by[f"{tid}|rules-only"]
        vals.append([cos, norm, float(fmt["margin"]), float(rule["margin"])])
    return np.mean(vals, axis=0)

targets = np.array([np.mean([float(by[f"{r['task_id']}|rules-only"]["correct"]) - float(by[f"{r['task_id']}|format-control"]["correct"]) for r in groups[p]]) for p in pairs])
base = np.array([np.mean([float(by[f"{r['task_id']}|format-control"]["margin"]) for r in groups[p]]) for p in pairs])

def loo_score(X, y):
    preds=[]
    for i in range(len(y)):
        train=np.arange(len(y)) != i
        mu=X[train].mean(axis=0); sd=X[train].std(axis=0); sd[sd<1e-8]=1
        z=(X[train]-mu)/sd; zi=(X[i]-mu)/sd
        lam=1.0
        A=z.T@z + lam*np.eye(z.shape[1]); b=z.T@y[train]
        beta=np.linalg.solve(A,b)
        preds.append(float(zi@beta + y[train].mean()))
    preds=np.array(preds); err=np.mean((preds-y)**2)
    corr=None if np.std(preds)==0 or np.std(y)==0 else float(np.corrcoef(preds,y)[0,1])
    return {"mse":float(err),"corr":corr,"predictions":preds.tolist()}

result={"pair_count":len(pairs),"targets":targets.tolist(),"pairs":pairs,"layers":{},"permutations":a.permutations}
cached_X={layer:np.stack([features(layer,p) for p in pairs]) for layer in range(1,25)}
for layer in range(1,25):
    X=cached_X[layer]
    result["layers"][str(layer)]={"all_features":loo_score(X,targets),"hidden_only":loo_score(X[:,:2],targets),"baseline_margin":loo_score(X[:,2:3],targets)}

rng=random.Random(a.seed)
observed=max((abs(v["all_features"]["corr"]) if v["all_features"]["corr"] is not None else -1) for v in result["layers"].values())
null=[]
for _ in range(a.permutations):
    yp=targets.copy(); rng.shuffle(yp)
    best=-1
    for layer in range(1,25):
        X=cached_X[layer]
        c=loo_score(X,yp)["corr"]
        if c is not None: best=max(best,abs(c))
    null.append(best)
result["observed_max_abs_corr"]=observed
result["max_corr_permutation_p"]=(1+sum(x>=observed for x in null))/(1+len(null))
Path(a.out).write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps({"pair_count":len(pairs),"observed_max_abs_corr":observed,"max_corr_permutation_p":result["max_corr_permutation_p"]},indent=2))
