"""Audited R191 paired control analysis; no partial-run inference."""
import argparse,hashlib,json,random
from collections import Counter
from round171_real_projects import ROOT
from round183_input_preflight import MODELS,SKILLS

def paired(left,right,seed=192):
    assert len(left)==len(right)>0
    delta=[int(a)-int(b) for a,b in zip(left,right)]
    rng=random.Random(seed);n=len(delta)
    boot=sorted(sum(delta[rng.randrange(n)] for _ in range(n))/n for _ in range(10000))
    return dict(n=n,effect=sum(delta)/n,improved=delta.count(1),regressed=delta.count(-1),
        unchanged=delta.count(0),task_bootstrap_ci95=[boot[249],boot[9749]],
        caveat='descriptive public-development interval; degenerate intervals do not prove zero population effect')

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',choices=MODELS,default='SmolLM2-1.7B-Instruct')
    name=p.parse_args().model
    path=ROOT/('outputs/round191_'+name+'_control_behavior.jsonl')
    audit=json.loads((ROOT/('outputs/round191_'+name+'_audit.json')).read_text())
    assert audit['audit_passed'] and audit['records']==220 and audit['model']==name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==audit['raw_sha256']
    manifest=json.loads((ROOT/'data/round188_control_manifest_v2.json').read_text())
    tasks=[t['task'] for t in manifest['tasks']];conditions=list(manifest['references'])
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    by={(r['task'],r['condition']):r for r in rows}
    assert len(rows)==len(by)==220 and set(by)=={(t,c) for t in tasks for c in conditions}
    summary={};comparisons={}
    for c in conditions:
        subset=[by[t,c] for t in tasks]
        summary[c]=dict(n=22,success=sum(r['success'] for r in subset),
            executed=sum(r['execution'] is not None for r in subset),
            rejected=sum(r['execution'] is None for r in subset),
            functional_failure=sum(r['execution'] is not None and not r['success'] for r in subset),
            budget_reached=sum(r['budget_reached'] for r in subset),
            output_tokens=sum(len(r['output_ids']) for r in subset),
            prompt_tokens=sum(r['prompt_tokens'] for r in subset),
            errors=dict(Counter(r['error'] for r in subset if r['error'])))
    pairs=[(c,'none') for c in conditions if c!='none']
    pairs += [(s,'format-control') for s in SKILLS]
    pairs += [(s,'structure-control:'+s) for s in SKILLS]
    pairs += [(s,other) for i,s in enumerate(SKILLS) for other in SKILLS[i+1:]]
    for left,right in pairs:
        entry=paired([by[t,left]['success'] for t in tasks],[by[t,right]['success'] for t in tasks])
        entry.update(left=left,right=right,per_task=[dict(task=t,
            left_success=by[t,left]['success'],right_success=by[t,right]['success']) for t in tasks])
        comparisons[left+' minus '+right]=entry
    result=dict(model=name,records=220,semantic_tasks=22,source_sha256=audit['raw_sha256'],
        summary=summary,comparisons=comparisons,
        bootstrap=dict(seed=192,resamples=10000,unit='authored semantic task',confidence=0.95),
        limitations=['exploratory multiple comparisons, not confirmatory significance tests',
            'public development only; independent task relation review pending',
            'structure controls not length matched; generic instruction semantics remain',
            'no causal family attribution or Skill selectivity established',
            'strict scores preserved; output-container sensitivity must be reported separately'])
    (ROOT/('outputs/round192_'+name+'_control_analysis.json')).write_text(json.dumps(result,indent=2)+'\n')
    lines=['# R192：显式控制条件的任务配对分析','',
        '模型：'+name+'。仅在R191的220条完整输入、输出解码及隔离评分重放审计通过后生成。22个公开开发任务，每任务10条件；220不是独立样本数。','',
        '| 条件 | 成功/22 | 进入执行 | 格式或静态拒绝 | 功能失败 | 输出预算耗尽 |',
        '|---|---:|---:|---:|---:|---:|']
    for c,e in summary.items():lines.append(f"| {c} | {e['success']} | {e['executed']} | {e['rejected']} | {e['functional_failure']} | {e['budget_reached']} |")
    lines += ['','| 配对比较 | 净变化pp | 修复/退步 | 任务Bootstrap区间pp |','|---|---:|---:|---|']
    for label,e in comparisons.items():
        lo,hi=e['task_bootstrap_ci95']
        lines.append(f"| {label} | {100*e['effect']:.1f} | {e['improved']}/{e['regressed']} | [{100*lo:.1f}, {100*hi:.1f}] |")
    lines += ['','全部比较为探索性描述，未进行多重比较后的确证检验。零观测变化产生的零宽区间不能证明总体无效。结构控制非token等长；跨域Skill未独立审核，不能自动称为Wrong。功能低分必须结合格式拒绝和预算耗尽解释。逐题配对、错误类型、输入输出token总量与原始文件哈希见同名JSON。']
    (ROOT/('ROUND192_'+name+'_CONTROL_ANALYSIS_2026-11-09.md')).write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(model=name,records=220,summary=summary)))

if __name__=='__main__':main()
