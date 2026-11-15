from __future__ import annotations
import argparse, json, random, statistics
from pathlib import Path
from collections import defaultdict

def read_rows(path): return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
def mean(v): return sum(v)/len(v) if v else None
def bootstrap_cluster(rows, value, cluster, B=5000, seed=20261107):
    groups=defaultdict(list)
    for r in rows: groups[r[cluster]].append(value(r))
    keys=list(groups); rng=random.Random(seed); vals=[]
    for _ in range(B):
        chosen=[keys[rng.randrange(len(keys))] for _ in keys]
        vals.append(mean([x for k in chosen for x in groups[k]]))
    vals.sort(); return {'mean':mean([value(r) for r in rows]),'ci95':[vals[int(.025*B)],vals[int(.975*B)]],'clusters':len(keys)}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--inputs',nargs='+',required=True); p.add_argument('--names',nargs='+',required=True); p.add_argument('--out',required=True); a=p.parse_args()
    allrows={n:read_rows(path) for n,path in zip(a.names,a.inputs)}
    by={}
    for name,rows in allrows.items():
        d=defaultdict(dict)
        for r in rows: d[(r['skill_sha256'],r['task_id'],r['condition'])]=r
        by[name]=d
    keys=sorted({k[0] for d in by.values() for k in d})
    matrix=[]; pair=[]
    for model,d in by.items():
      for skill in keys:
        rs=[]
        for (sha,task,c),r in d.items():
          if sha==skill and c=='skill' and (sha,task,'format-control') in d:
            f=d[(sha,task,'format-control')]
            rs.append({'skill_sha256':sha,'task_id':task,'delta_accuracy':int(r['correct'])-int(f['correct']),'delta_margin':r['margin']-f['margin']})
        if rs:
          matrix.append({'model':model,'skill_sha256':skill,'n_tasks':len(rs),'accuracy_delta':mean([x['delta_accuracy'] for x in rs]),'margin_delta':mean([x['delta_margin'] for x in rs]),'accuracy_task_bootstrap':bootstrap_cluster(rs,lambda x:x['delta_accuracy'],'task_id'),'margin_task_bootstrap':bootstrap_cluster(rs,lambda x:x['delta_margin'],'task_id')})
          pair.extend([{**x,'model':model} for x in rs])
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.with_suffix('.matrix.json').write_text(json.dumps(matrix,ensure_ascii=False,indent=2),encoding='utf-8')
    out.with_suffix('.paired.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in pair),encoding='utf-8')
    summary={'models':a.names,'skills':len(keys),'matrix_rows':len(matrix),'paired_rows':len(pair),'note':'skill labels are SHA256; relevance labels require an external task-skill annotation and are not inferred from prompt length'}
    out.with_suffix('.summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
