"""Paired model-Skill interactions, accepting only complete audited R191 data."""
import argparse
import hashlib
import itertools
import json
import random
from round171_real_projects import ROOT
from round183_input_preflight import MODELS, SKILLS


def centered(matrix):
    n, k = len(matrix), len(matrix[0])
    grand = sum(map(sum, matrix)) / (n*k)
    row = [sum(r)/k for r in matrix]
    col = [sum(matrix[i][j] for i in range(n))/n for j in range(k)]
    return [[matrix[i][j]-row[i]-col[j]+grand for j in range(k)] for i in range(n)]


def interval(values, draws):
    estimates = sorted(sum(values[i] for i in d)/len(d) for d in draws)
    return [estimates[249], estimates[9749]]


def interaction_intervals(vectors, names, skills, draws):
    samples=[[[] for _ in skills] for _ in names]
    for draw in draws:
        table=centered([[sum(vectors[m,s][i] for i in draw)/len(draw)
                         for s in skills] for m in names])
        for mi in range(len(names)):
            for si in range(len(skills)):
                samples[mi][si].append(table[mi][si])
    assert len(draws)==10000
    return [[[sorted(cell)[249],sorted(cell)[9749]] for cell in row]
            for row in samples]


def self_test():
    # Additive model and Skill effects must disappear after double centering.
    assert all(abs(x)<1e-12 for r in centered([[1,2,4],[3,4,6]]) for x in r)
    a = centered([[1,0],[0,1]])
    assert a == [[0.5,-0.5],[-0.5,0.5]]
    # Same task resample must preserve paired changes, not resample conditions separately.
    v = [1,-1,0,0]
    assert sum(v)/len(v)==0 and sum(v[i] for i in [0,0,2,3])/4==0.5
    names=['a','b']; skills=['x','y']
    draws=[[0,0],[1,1]]*5000
    # A common task shock must cancel at every draw, not only in the mean.
    additive={('a','x'):[0,1],('a','y'):[1,2],
              ('b','x'):[2,3],('b','y'):[3,4]}
    assert interaction_intervals(additive,names,skills,draws)==[
        [[0,0],[0,0]],[[0,0],[0,0]]]
    # First task has +1/2 diagonal interaction; second has -1/2.
    crossing={('a','x'):[1,0],('a','y'):[0,1],
              ('b','x'):[0,1],('b','y'):[1,0]}
    assert interaction_intervals(crossing,names,skills,draws)==[
        [[-0.5,0.5],[-0.5,0.5]],[[-0.5,0.5],[-0.5,0.5]]]
    print('interaction arithmetic and paired resampling checks passed')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--models',nargs='+',choices=MODELS)
    p.add_argument('--self-test',action='store_true')
    args=p.parse_args()
    if args.self_test:
        self_test()
        return
    names=args.models or list(MODELS)
    assert len(names)>=2 and len(set(names))==len(names)
    manifest=json.loads((ROOT/'data/round188_control_manifest_v2.json').read_text())
    tasks=[t['task'] for t in manifest['tasks']]
    conditions=list(manifest['references'])
    data={}; provenance={}
    for name in names:
        path=ROOT/('outputs/round191_'+name+'_control_behavior.jsonl')
        audit=json.loads((ROOT/('outputs/round191_'+name+'_audit.json')).read_text())
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert audit['audit_passed'] and audit['model']==name and audit['records']==220
        assert audit['raw_sha256']==digest
        rows=[json.loads(s) for s in path.read_text().splitlines()]
        by={(r['task'],r['condition']):r for r in rows}
        assert len(rows)==len(by)==220
        assert set(by)==set(itertools.product(tasks,conditions))
        assert all(r['model']==name and r['dtype']=='bfloat16' and not r['quantized'] for r in rows)
        data[name]=by;provenance[name]=digest
    first=data[names[0]]
    assert all(data[m][key]['user']==first[key]['user'] for m in names for key in first)
    rng=random.Random(206)
    draws=[[rng.randrange(len(tasks)) for _ in tasks] for _ in range(10000)]
    results={}
    for baseline in ['none','format-control','own-structure']:
        vectors={}
        for m in names:
            for s in SKILLS:
                control='structure-control:'+s if baseline=='own-structure' else baseline
                vectors[m,s]=[int(data[m][t,s]['success'])-int(data[m][t,control]['success']) for t in tasks]
        gains=[[sum(vectors[m,s])/len(tasks) for s in SKILLS] for m in names]
        interaction=centered(gains)
        # Resample the whole model x Skill table using the same task indices.
        # Pairwise model contrasts alone do not quantify the uncertainty of I_ms.
        interaction_ci=interaction_intervals(vectors,names,SKILLS,draws)
        cells=[]
        for mi,m in enumerate(names):
            for si,s in enumerate(SKILLS):
                v=vectors[m,s]
                control='structure-control:'+s if baseline=='own-structure' else baseline
                cells.append(dict(model=m,skill=s,control=control,
                    skill_success=sum(bool(data[m][t,s]['success']) for t in tasks),
                    control_success=sum(bool(data[m][t,control]['success']) for t in tasks),
                    improved=v.count(1),regressed=v.count(-1),unchanged=v.count(0),
                    per_task_gain=v,gain_ci95=interval(v,draws)))
        pairs=[]
        for a,b in itertools.combinations(names,2):
            for s in SKILLS:
                v=[x-y for x,y in zip(vectors[a,s],vectors[b,s])]
                pairs.append(dict(model_a=a,model_b=b,skill=s,difference_in_gain=sum(v)/len(v),
                                  task_bootstrap_ci95=interval(v,draws),per_task=v))
        results[baseline]=dict(gain_matrix=gains,double_centered_interaction=interaction,
                               interaction_task_bootstrap_ci95=interaction_ci,
                               cells=cells,
                               paired_model_gain_differences=pairs)
    payload=dict(models=names,skills=list(SKILLS),tasks=tasks,records_per_model=220,
        source_sha256=provenance,results=results,seed=206,resamples=10000,
        rank_bound=min(len(names)-1,len(SKILLS)-1),
        limitations=['public development; exploratory multiple comparisons',
            'same task indices jointly resampled across models and conditions',
            'no independent relevance review; cross-domain does not imply wrong Skill',
            'structure controls not token-length matched',
            'low rank is constrained by matrix size, not evidence of latent ability dimensions',
            'low success and zero-width bootstrap intervals do not prove absence of population effects'])
    tag='__'.join(names)
    out=ROOT/('outputs/round206_'+tag+'_cross_model_controls.json')
    assert not out.exists(), 'Refuse to overwrite an existing analysis'
    out.write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(dict(output=str(out),models=names,semantic_tasks=len(tasks))))


if __name__=='__main__':main()
