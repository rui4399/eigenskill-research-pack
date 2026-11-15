"""Compare completed frozen matrices, with uniform posthoc container diagnostic."""
import json,hashlib,random
from collections import Counter
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round179_project_repair import grade
from round187_container_diagnostic import normalize

def interval(values):
    rng=random.Random(189)
    boot=sorted(sum(rng.choice(values) for _ in values)/len(values) for _ in range(5000))
    return [boot[124],boot[4874]]

def main():
    cases={**C171,**C173,**C181};models={};provenance={};aliases=[]
    for rid,name in [(184,'Qwen2.5-1.5B-Instruct'),(185,'OLMo-2-0425-1B-Instruct')]:
        audit=json.loads((ROOT/f'outputs/round{rid}_audit.json').read_text())
        assert audit['audit_passed'] and audit['records']==90
        path=ROOT/f'outputs/round{rid}_qwen25_development_matrix.jsonl'
        rows=[json.loads(s) for s in path.read_text().splitlines()]
        assert len(rows)==len({(r['task'],r['condition']) for r in rows})==90
        assert all(r['model'].split('/')[-1]==name for r in rows)
        for r in rows:
            r['diagnostic_success']=r['success']
            normalized=normalize(r['raw_output'])
            if normalized!=r['raw_output']:
                result=None;error=None
                try:result=grade(cases[r['task']],normalized)
                except (ValueError,SyntaxError) as exc:error=str(exc)
                r['diagnostic_success']=bool(result and result['exit_code']==0)
                aliases.append(dict(model=name,task=r['task'],condition=r['condition'],
                    strict_success=r['success'],diagnostic_success=r['diagnostic_success'],execution=result,error=error))
        models[name]={(r['task'],r['condition']):r for r in rows}
        provenance[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    q,o=list(models);assert models[q].keys()==models[o].keys()
    for key in models[q]:assert models[q][key]['user']==models[o][key]['user']
    conditions=sorted({c for _,c in models[q]});summary={};contrasts=[]
    for name,rows in models.items():
        summary[name]={}
        for c in conditions:
            selected=[r for (t,condition),r in rows.items() if condition==c]
            entry=dict(n=18,strict_success=sum(r['success'] for r in selected),
                diagnostic_success=sum(r['diagnostic_success'] for r in selected),
                executed=sum(r['execution'] is not None for r in selected),
                rejected=sum(r['execution'] is None for r in selected),
                execution_failed=sum(r['execution'] is not None and not r['success'] for r in selected),
                budget_reached=sum(r['budget_reached'] for r in selected),
                errors=dict(Counter(r['error'] for r in selected if r['error'])))
            for metric in ['success','diagnostic_success']:
                differences=[int(rows[t,c][metric])-int(rows[t,'none'][metric]) for t in cases]
                entry[metric+'_vs_none']=dict(improved=differences.count(1),regressed=differences.count(-1),
                    mean=sum(differences)/18,task_bootstrap_ci=interval(differences))
            summary[name][c]=entry
    for c in conditions:
        for metric in ['success','diagnostic_success']:
            values=[(int(models[q][t,c][metric])-int(models[q][t,'none'][metric]))-
                    (int(models[o][t,c][metric])-int(models[o][t,'none'][metric])) for t in cases]
            contrasts.append(dict(condition=c,metric=metric,order=q+' minus '+o,
                effect=sum(values)/18,task_bootstrap_ci=interval(values)))
    result=dict(records=180,semantic_tasks=18,source_sha256=provenance,summary=summary,
        aliases=aliases,model_skill_gain_contrasts=contrasts,bootstrap=dict(seed=189,resamples=5000,
        unit='one authored task; shared task sampled jointly across models/conditions'),
        limitations=['public development tasks, not unseen tests','no independent relation review',
            'no format/structure-control behavior runs','small sample and floor effects',
            'bootstrap intervals descriptive; zero observed variation can give degenerate intervals',
            'one model per training family does not identify a family effect'])
    (ROOT/'outputs/round189_cross_model_comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['# R189：冻结开发矩阵的双模型配对比较','',
        '两模型各90条真实BF16生成，18道相同公开开发任务，None与四完整Skill。官方模板各自不同，user逐字一致；R184/R185原输入、解码与执行重放审计均已通过。原严格成绩不改。','',
        '| 模型 | 条件 | 严格成功/18 | py别名诊断成功/18 | 进入执行 | 格式/静态拒绝 | 执行失败 | 耗尽生成预算 |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for name in models:
        for c,e in summary[name].items():
            lines.append(f"| {name} | {c} | {e['strict_success']} | {e['diagnostic_success']} | {e['executed']} | {e['rejected']} | {e['execution_failed']} | {e['budget_reached']} |")
    lines+=['','py别名敏感性诊断对两模型统一应用，只重评完整单一py围栏，不清理外围解释或放宽AST权限。诊断不是新的模型生成，也不替代严格历史分数。','',
        '逐题相对None的修复/退步、5000次任务配对bootstrap区间、跨模型增益差、每条别名重评和原始文件SHA256见 outputs/round189_cross_model_comparison.json。区间单位是18道任务，不是180条条件记录；无观测变异时区间可退化，不能解读为证明总体效应精确为零。','',
        '当前低成功率与格式拒绝限制了效应判断。不能据此确认Skill特异性、模型家族机制或预测选择方法收益。结构控制只有R188输入预检，尚无行为结果。本比较仅使用冻结的18个开发场景；场景扩充进度另见R190报告。']
    (ROOT/'ROUND189_CROSS_MODEL_COMPARISON_2026-11-09.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(summary=summary,alias_records=len(aliases))))

if __name__=='__main__':main()
