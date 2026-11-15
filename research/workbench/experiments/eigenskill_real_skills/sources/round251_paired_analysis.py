"""Exploratory paired effects; refuse incomplete or unaudited R251 batches."""
import argparse, hashlib, json
from collections import defaultdict
import numpy as np
from round171_real_projects import ROOT

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',required=True)
    p.add_argument('--readiness-only',action='store_true');a=p.parse_args()
    mp=ROOT/'data/round250_development_acceptance_v2.json'
    manifest=json.loads(mp.read_text());digest=hashlib.sha256(mp.read_bytes()).hexdigest()
    fp=ROOT/'data/round243_candidate_scenario_families.json'
    family=json.loads(fp.read_text())
    assert family['source_sha256']==manifest['parent_manifest_sha256']
    assignment={r['task']:r['candidate_family'] for r in family['assignments']}
    tasks=[r['task'] for r in manifest['tasks']]
    assert set(tasks)==set(assignment) and len(tasks)==78
    groups=defaultdict(list)
    for i,t in enumerate(tasks):groups[assignment[t]].append(i)
    assert len(groups)==50
    readiness=dict(tasks=78,candidate_families=50,independent_review=False,
        bootstrap_replicates=10000,seed=251,estimand='Task-weighted paired difference; sample candidate families with replacement, retaining all member tasks',
        comparisons='All nine conditions versus format-control, all non-none conditions versus none, and four Skills versus their matched structure controls; exploratory, no confirmatory p values',
        limitations=['Author grouping only; confidence intervals conditional on this grouping',
        'No Relevant/Irrelevant/Conflicting subgroup claims before independent review',
        'Public development; not independent replication; analysis specified after generation began'])
    if a.readiness_only:print(json.dumps(readiness));return
    source=ROOT/f'outputs/round251_{a.model}_acceptance_behavior.jsonl'
    raw=source.read_bytes();rows=[json.loads(x) for x in raw.splitlines()]
    audit=json.loads((ROOT/f'outputs/round252_{a.model}_integrity_snapshot.json').read_text())
    assert audit['complete'] and audit['captured_sha256']==hashlib.sha256(raw).hexdigest()
    assert audit['input_manifest_sha256']==digest
    # Saved-score consistency alone is insufficient: require the final actual
    # grader replay over precisely these bytes before releasing paired effects.
    replay_path=ROOT/f'outputs/round251_{a.model}_grader_replay_780.json'
    replay=json.loads(replay_path.read_text())
    assert replay['model']==a.model and replay['complete']
    assert replay['captured_records']==780 and replay['mismatches']==0
    assert replay['captured_sha256']==hashlib.sha256(raw).hexdigest()
    assert replay['captured_bytes']==len(raw)
    cells={(r['task'],r['condition']):r for r in rows}
    assert len(cells)==len(rows)==780
    assert set(cells)=={(t,c) for t in tasks for c in manifest['references']}
    for r in rows:assert r['model']==a.model and r['input_manifest_sha256']==digest
    rng=np.random.default_rng(251);g=list(groups.values())
    # Identical resamples for every contrast preserve dependence between contrasts.
    draws=rng.integers(0,len(g),size=(10000,len(g)))
    sizes=np.array([len(x) for x in g]);den=sizes[draws].sum(axis=1)
    absolute={c:dict(successes=sum(int(cells[t,c]['success']) for t in tasks),
        tasks=len(tasks),accuracy_percent=100*sum(int(cells[t,c]['success']) for t in tasks)/len(tasks))
        for c in manifest['references']}
    # Budget exhaustion is part of the frozen end-to-end outcome. Never remove
    # these rows or condition on successful parsing when estimating Skill gains.
    execution_diagnostics={}
    for c in manifest['references']:
        records=[cells[t,c] for t in tasks]
        lengths=np.array([len(r['output_ids']) for r in records])
        for r in records:
            assert 0 < len(r['output_ids']) <= r['max_new_tokens']
            assert r['budget_reached']==(len(r['output_ids'])==r['max_new_tokens'])
        rejected=sum(r['execution'] is None for r in records)
        failed=sum(r['execution'] is not None and r['execution']['exit_code']!=0 for r in records)
        passed=sum(r['execution'] is not None and r['execution']['exit_code']==0 for r in records)
        assert rejected+failed+passed==len(tasks)
        assert passed==absolute[c]['successes']
        execution_diagnostics[c]=dict(tasks=len(tasks),submission_rejected=rejected,
            execution_failed=failed,execution_passed=passed,
            execution_timeouts=sum(bool(r['execution'] and r['execution'].get('timeout')) for r in records),
            output_budget_reached=sum(r['budget_reached'] for r in records),
            input_tokens_total=sum(r['prompt_tokens'] for r in records),
            generated_tokens_total=int(lengths.sum()),
            generated_tokens_mean=float(lengths.mean()),
            generated_tokens_median=float(np.median(lengths)),
            generated_tokens_p95=float(np.quantile(lengths,.95)),
            generated_tokens_per_public_pass=(float(lengths.sum()/passed) if passed else None))
    def contrast(c,control):
        d=np.array([int(cells[t,c]['success'])-int(cells[t,control]['success']) for t in tasks])
        totals=np.array([d[ix].sum() for ix in g])
        samples=totals[draws].sum(axis=1)/den
        return dict(delta_pp=float(d.mean()*100),repaired=int((d==1).sum()),regressed=int((d==-1).sum()),
            candidate_family_bootstrap_95_pp=(np.quantile(samples,[.025,.975])*100).tolist())
    effects={c:contrast(c,'format-control') for c in manifest['references'] if c!='format-control'}
    versus_none={c:contrast(c,'none') for c in manifest['references'] if c!='none'}
    matched={c:contrast(c,'structure-control:'+c) for c in manifest['references']
        if 'structure-control:'+c in manifest['references']}
    assert len(matched)==4
    target=ROOT/f'outputs/round251_{a.model}_paired_analysis.json'
    assert not target.exists(),'Refuse to overwrite frozen analysis'
    target.write_text(json.dumps(dict(**readiness,model=a.model,raw_sha256=hashlib.sha256(raw).hexdigest(),
        family_sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
        grader_replay_sha256=hashlib.sha256(replay_path.read_bytes()).hexdigest(),
        analysis_script_sha256=hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest(),
        absolute=absolute,effects=effects,versus_none=versus_none,matched_structure=matched,
        execution_diagnostics=execution_diagnostics,
        diagnostic_notes=['All tasks retained regardless of budget or parsing outcome.',
            'Budget reached is a length flag, not by itself proof of a missing EOS or invalid program.',
            'Timeouts are a subset of execution failures, not an additional outcome category.',
            'Generated tokens per public pass is total generation divided by passes; null when zero passes.',
            'Token counts measure usage, not latency, FLOPs, or financial cost.']),indent=2)+'\n')
    print(json.dumps(dict(model=a.model,contrasts=len(effects),output=str(target))))

if __name__=='__main__':main()
