"""Descriptive paired outcome transitions; no rescoring or new model calls."""
import collections
import hashlib
import json
from round215_failure_diagnostics import ROOT, MODELS

SKILLS=['systematic-debugging','verification-before-completion','property-based-testing','mcp-builder']

def stage(row):
    if row['success']:return 'pass'
    return 'rejected' if row['execution'] is None else 'executed_fail'

def main():
    output={}
    report=['# R229：Skill 条件下的逐题失败阶段转换','','本轮补充 R192 的边际计数与 R228 的错误分类：比较同一道题的两条冻结输出，不重新评分，也不重新生成。每个比较包含22道公开开发任务，不等于22个已确认独立场景。','','|模型|Skill|对照|净成功数变化|拒绝→成功|执行失败→成功|成功→拒绝|成功→执行失败|拒绝→执行失败|执行失败→拒绝|','|---|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for model in MODELS+['Qwen3.5-0.8B']:
        path=ROOT/f'outputs/round191_{model}_control_behavior.jsonl'
        audit=json.loads((ROOT/f'outputs/round191_{model}_audit.json').read_text())
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert audit['audit_passed'] and digest==audit['raw_sha256']
        rows=[json.loads(s) for s in path.read_text().splitlines()]
        by={(r['task'],r['condition']):r for r in rows}
        tasks=sorted({r['task'] for r in rows})
        assert len(tasks)==22 and len(by)==len(rows)==220
        comparisons=[]
        for skill in SKILLS:
            for baseline in ['none','format-control','structure-control:'+skill]:
                details=[dict(task=t,baseline_stage=stage(by[t,baseline]),skill_stage=stage(by[t,skill]),
                              baseline_budget_reached=by[t,baseline]['budget_reached'],skill_budget_reached=by[t,skill]['budget_reached']) for t in tasks]
                counts=collections.Counter(d['baseline_stage']+'->'+d['skill_stage'] for d in details)
                gains=counts['rejected->pass']+counts['executed_fail->pass']
                losses=counts['pass->rejected']+counts['pass->executed_fail']
                delta=sum(int(by[t,skill]['success'])-int(by[t,baseline]['success']) for t in tasks)
                assert sum(counts.values())==22 and gains-losses==delta
                comparisons.append(dict(skill=skill,baseline=baseline,transitions=dict(counts),net_pass_change=delta,per_task=details))
                cells=[counts[k] for k in ['rejected->pass','executed_fail->pass','pass->rejected','pass->executed_fail','rejected->executed_fail','executed_fail->rejected']]
                report.append('|'+ '|'.join(map(str,[model,skill,baseline,delta]+cells))+'|')
        output[model]=dict(raw_sha256=digest,comparisons=comparisons)
    report+=['','## 解释边界','','拒绝→执行失败只表示进入评分执行阶段，不是修复成功。拒绝→成功与执行失败→成功都是严格协议下观测到的逐题成功转换，但不能单凭此表分解语义规则和格式的因果贡献。两条输出来自不同提示，内部实现、长度与生成轨迹都可能变化。','','不报告“仅在已执行样本上的成功率”作为条件效果：能否进入执行本身受提示条件影响，按它筛选会改变比较样本。所有净变化均使用同一组22道任务。预算标记在逐题数据中保留。','','本轮48项比较属于历史公开开发结果的描述性诊断，不新增显著性声明，不根据这些结果给任务补写适用性标签。跨领域 Skill 仍称 Alternative，不能自动称 Wrong。后续应先完成场景族与适用性审核，再用新冻结任务检验候选收益。']
    (ROOT/'outputs/round229_paired_failure_transitions.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'ROUND229_PAIRED_FAILURE_TRANSITIONS_2026-11-09.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print(json.dumps(dict(models=len(output),paired_comparisons=sum(len(d['comparisons']) for d in output.values()),task_pairs=1056,model_generations=0)))

if __name__=='__main__':main()
