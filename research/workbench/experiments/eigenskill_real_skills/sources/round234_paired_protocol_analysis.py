"""Analyze only a complete R231 paired diagnostic; preserve all failures."""
import argparse
import hashlib
import json
from collections import Counter
from round171_real_projects import ROOT
from round215_failure_diagnostics import category

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args()
    raw=ROOT/f'outputs/round231_{a.model}_paired_protocol.jsonl'
    meta=json.loads(raw.with_suffix('.manifest.json').read_text())
    rows=[json.loads(s) for s in raw.read_text().splitlines()]
    assert len(rows)==80, 'Incomplete diagnostic; no partial inference'
    key=lambda r:(r['task'],r['condition'],r['version'])
    by={key(r):r for r in rows};jobs={key(r):r for r in meta['jobs_preflight']}
    assert len(by)==len(jobs)==80 and by.keys()==jobs.keys()
    assert meta['runner_sha256']==hashlib.sha256((ROOT/'sources/round231_paired_protocol_diagnostic.py').read_bytes()).hexdigest()
    for version,r in [('original',226),('revised',230)]:
        assert meta['manifests'][version]==hashlib.sha256((ROOT/f'data/round{r}_development_manifest.json').read_bytes()).hexdigest()
    for k,r in by.items():
        assert r['model']==a.model and r['dtype']=='bfloat16' and r['quantized'] is False
        for field,value in jobs[k].items():assert r[field]==value,(k,field)
        assert hashlib.sha256(r['prompt'].encode()).hexdigest()==r['prompt_sha256']
        assert r['prompt_tokens']+r['max_new_tokens']<=r['context_budget']
        assert r['success']==bool(r['execution'] and r['execution']['exit_code']==0)
    pairs=[]
    for task,condition,version in by:
        if version!='original':continue
        x=by[task,condition,'original'];y=by[task,condition,'revised']
        pairs.append(dict(task=task,condition=condition,original=x['success'],revised=y['success'],
            change=int(y['success'])-int(x['success']),original_budget=x['budget_reached'],revised_budget=y['budget_reached'],
            original_stage=category(x),revised_stage=category(y)))
    per_condition={}
    for condition in sorted({r['condition'] for r in pairs}):
        group=[r for r in pairs if r['condition']==condition]
        assert len(group)==4
        per_condition[condition]=dict(original=sum(r['original'] for r in group),revised=sum(r['revised'] for r in group),
            improved=sum(r['change']==1 for r in group),regressed=sum(r['change']==-1 for r in group))
    payload=dict(model=a.model,records=80,semantic_tasks=4,paired_records=40,
        raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),pairs=pairs,per_condition=per_condition,
        output_budget_hits=dict(Counter(r['version'] for r in rows if r['budget_reached'])),
        failure_stages={v:dict(Counter(category(r) for r in rows if r['version']==v)) for v in ('original','revised')},
        stage_transitions=dict(Counter(r['original_stage']+' -> '+r['revised_stage'] for r in pairs)),
        limitations=['public development diagnostic; four semantic tasks, not forty independent pairs',
        'same tasks repeated across conditions; descriptive counts only',
        'no new grading, no selective removal of failures; no independent replication'])
    out=ROOT/f'outputs/round234_{a.model}_paired_protocol_analysis.json'
    assert not out.exists();out.write_text(json.dumps(payload,indent=2)+'\n')
    lines=['# R234：配对指令诊断 '+a.model,'','80条输出完整核验通过；4道公开开发任务，40组重复条件配对。所有失败保留，无重新评分。',
        '','| 条件 | 原始成功/4 | 修复成功/4 | 修复题数 | 退步题数 |','|---|---:|---:|---:|---:|']
    for c,r in per_condition.items():lines.append(f"| {c} | {r['original']} | {r['revised']} | {r['improved']} | {r['regressed']} |")
    lines.extend(['','## 评分阶段转换','','|原始阶段 → 修复阶段|记录数|','|---|---:|'])
    for stage,count in sorted(payload['stage_transitions'].items()):lines.append(f'|{stage}|{count}|')
    lines.extend(['','以上仅描述评分流程位置，不能把进入执行等同于能力恢复。输出预算命中数：'+json.dumps(payload['output_budget_hits'])+'；此标记与失败类别可重叠。'])
    lines.extend(['','四道原题不能支持总体稳定收益或因果机制结论。40组配对不是40道独立任务。不得将公开开发诊断称为独立复现。',
        '',f'原始输出 SHA256：{payload["raw_sha256"]}；逐题转换见 {out.name}。'])
    report=ROOT/f'ROUND234_{a.model}_PAIRED_PROTOCOL_2026-11-09.md'
    assert not report.exists();report.write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(model=a.model,records=80,semantic_tasks=4,per_condition=per_condition)))

if __name__=='__main__':main()
