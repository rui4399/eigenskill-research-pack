import argparse, json, collections
from pathlib import Path
import numpy as np

def bootstrap(vals, n=10000, seed=17):
    vals=np.asarray(vals,float)
    rng=np.random.default_rng(seed)
    if len(vals)==0: return [None,None,None]
    means=[]
    for _ in range(n): means.append(vals[rng.integers(0,len(vals),len(vals))].mean())
    return [float(vals.mean()), float(np.quantile(means,.025)), float(np.quantile(means,.975))]

ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--out',required=True)
a=ap.parse_args()
rows=[json.loads(x) for x in Path(a.input).read_text(encoding='utf-8').splitlines() if x.strip()]
groups=collections.defaultdict(dict)
for r in rows: groups[(r['task_id'],r['condition'])][int(r['stage'])]=r
conditions=sorted({k[1] for k in groups})
out={'input':a.input,'n_rows':len(rows),'n_groups':len(groups),'conditions':conditions,'by_condition':{}}
for c in conditions:
    gs=[v for (tid,cc),v in groups.items() if cc==c and len(v)==3]
    pat=collections.Counter(''.join('C' if g[s]['correct'] else 'X' for s in (1,2,3)) for g in gs)
    trans=collections.Counter()
    for g in gs:
        trans[f"s1_{'C' if g[1]['correct'] else 'X'}_to_s2_{'C' if g[2]['correct'] else 'X'}"]+=1
        trans[f"s2_{'C' if g[2]['correct'] else 'X'}_to_s3_{'C' if g[3]['correct'] else 'X'}"]+=1
    acc={str(s):sum(g[s]['correct'] for g in gs)/len(gs) if gs else None for s in (1,2,3)}
    out['by_condition'][c]={'n':len(gs),'accuracy':acc,'patterns':dict(pat),'transitions':dict(trans)}
    pos=collections.defaultdict(lambda: collections.Counter())
    for g in gs:
        tid=next(iter(g.values()))['task_id']; posname=tid.rsplit('-',1)[-1]
        pos[posname]['n']+=1
        for s in (1,2,3): pos[posname][f's{s}_correct']+=int(g[s]['correct'])
    out['by_condition'][c]['positions']={p:dict(v) for p,v in pos.items()}
pair_ids=sorted({v['pair_id'] for v in rows})
out['pair_ids']=pair_ids
for c in conditions:
    vals=[]
    for pid in pair_ids:
        gs=[v for (tid,cc),v in groups.items() if cc==c and v[1]['pair_id']==pid and len(v)==3]
        if gs: vals.append(sum(g[1]['correct']+g[2]['correct']+g[3]['correct'] for g in gs)/(3*len(gs)))
    out['by_condition'][c]['pair_bootstrap_overall']=bootstrap(vals)
Path(a.out).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'groups':len(groups),'conditions':conditions,'out':a.out},ensure_ascii=False))
