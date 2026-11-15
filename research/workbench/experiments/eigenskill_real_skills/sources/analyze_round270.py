"""Paired descriptive H1 feasibility analysis on pre-used development tasks."""
import collections,hashlib,json,random
from pathlib import Path
from round269_protocol_calibration import ROOT,grade
from round269_tasks import tasks

def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    path=ROOT/'outputs/round270_Qwen3.5-0.8B_skill_utility.jsonl'
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    assert len(rows)==120 and len({(r['task'],r['condition']) for r in rows})==120
    manifest_path=ROOT/'data/round270_skill_utility_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    assert all(r['manifest_sha256']==sha(manifest_path.read_bytes()) for r in rows)
    assert all(r['prompt_tokens']+768<=r['context_budget'] for r in rows)
    lookup={t['task']:t for t in tasks()}
    paired={(r['task'],r['condition']):r for r in rows}
    conditions=manifest['conditions']
    counts={}
    for c in conditions:
        sub=[r for r in rows if r['condition']==c]
        counts[c]={k:sum(bool(r[k]) for r in sub) for k in ['format_valid','execution_entered','execution_success','hidden_pass','budget_reached']}
        counts[c]['output_tokens']={'mean':sum(len(r['output_ids']) for r in sub)/24,'min':min(len(r['output_ids']) for r in sub),'max':max(len(r['output_ids']) for r in sub)}
        counts[c]['prompt_tokens']={'mean':sum(r['prompt_tokens'] for r in sub)/24,'min':min(r['prompt_tokens'] for r in sub),'max':max(r['prompt_tokens'] for r in sub)}
    paired_stats={}
    rng=random.Random(270)
    for c in ['none','relevant','irrelevant','structure']:
        diff=[int(paired[t,c]['hidden_pass'])-int(paired[t,'format']['hidden_pass']) for t in sorted(lookup)]
        boots=sorted(sum(rng.choice(diff) for _ in diff)/24 for _ in range(10000))
        paired_stats[c+'_minus_format']=dict(mean=sum(diff)/24,repaired=sum(x==1 for x in diff),regressed=sum(x==-1 for x in diff),unchanged=sum(x==0 for x in diff),exploratory_task_bootstrap_95=[boots[249],boots[9749]])
    diff=[int(paired[t,'relevant']['hidden_pass'])-int(paired[t,'irrelevant']['hidden_pass']) for t in sorted(lookup)]
    paired_stats['relevant_minus_irrelevant']=dict(mean=sum(diff)/24,repaired=sum(x==1 for x in diff),regressed=sum(x==-1 for x in diff))
    per_task=[]
    for t in sorted(lookup):
        per_task.append(dict(task=t,domain=lookup[t]['domain'],difficulty=lookup[t]['difficulty'],scores={c:paired[t,c]['hidden_pass'] for c in conditions},prompt_tokens={c:paired[t,c]['prompt_tokens'] for c in conditions},output_tokens={c:len(paired[t,c]['output_ids']) for c in conditions},input_sha256={c:paired[t,c]['user_sha256'] for c in conditions}))
    # Re-run frozen scorer on raw generation. Never alter original rows.
    replay=[]
    for r in rows:
        score=grade(lookup[r['task']],r['raw_output'],'canonical')
        mismatches={k:[r[k],score[k]] for k in ['format_valid','execution_entered','execution_success','hidden_pass','error'] if r[k]!=score[k]}
        replay.append(dict(task=r['task'],condition=r['condition'],raw_sha256=sha(r['raw_output'].encode()),match=not mismatches,mismatches=mismatches))
    old=[json.loads(s) for s in (ROOT/'outputs/round269_Qwen3.5-0.8B_protocol_calibration.jsonl').read_text().splitlines()]
    old_format={r['task']:r for r in old if r['interface']=='canonical'}
    baseline_match=sum(paired[t,'format']['output_ids']==old_format[t]['output_ids'] for t in lookup)
    result=dict(raw_sha256=sha(path.read_bytes()),manifest_sha256=sha(manifest_path.read_bytes()),records=120,counts=counts,paired=paired_stats,score_replay_mismatches=sum(not x['match'] for x in replay),r269_format_exact_token_match=baseline_match,task_count=24,relation_labels='author provisional, unreviewed',evidence_level='development exploration; tasks reused from R269')
    (ROOT/'outputs/round270_summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    (ROOT/'outputs/round270_per_task.json').write_text(json.dumps(per_task,ensure_ascii=False,indent=2))
    (ROOT/'outputs/round270_score_replay.json').write_text(json.dumps(replay,ensure_ascii=False,indent=2))
    lines=['# R270：真实 Skill 条件下的开发阶段功能效用试验','',
    'Qwen3.5-0.8B BF16；R269同一批24道作者开发题；五条件各24次，全部120次真实生成。Canonical v4冻结评分、贪心解码、768新token。没有量化、训练、权重编辑或激活干预。本轮不能作为独立任务确认。',
    '', '|条件|格式有效|成功导入|功能通过|平均提示tokens|平均生成tokens|', '|---|---:|---:|---:|---:|---:|']
    for c,v in counts.items():lines.append(f"|{c}|{v['format_valid']}/24|{v['execution_success']}/24|{v['hidden_pass']}/24|{v['prompt_tokens']['mean']:.1f}|{v['output_tokens']['mean']:.1f}|")
    lines+=['','## 逐题配对','', '|相对Format|净差|修复|退化|不变|探索性逐题Bootstrap 95%|', '|---|---:|---:|---:|---:|---:|']
    for c in ['none','relevant','irrelevant','structure']:
        x=paired_stats[c+'_minus_format'];lines.append(f"|{c}|{x['mean']*100:+.1f} pp|{x['repaired']}|{x['regressed']}|{x['unchanged']}|[{x['exploratory_task_bootstrap_95'][0]*100:+.1f},{x['exploratory_task_bootstrap_95'][1]*100:+.1f}] pp|")
    x=paired_stats['relevant_minus_irrelevant'];lines+=['',f"Relevant−Irrelevant：{x['mean']*100:+.1f} pp；逐题Relevant胜{x['repaired']}题、负{x['regressed']}题。",'',
    '上述区间以24道题为重采样单位，仅描述开发集不确定性；未经审核的题目可能同族，不能视为独立家族簇区间或确认性显著性。五条件是同一题的配对观察，不是120道独立题。',
    '', '## 协议核查','',
    f"120条原始输出逐条以冻结Canonical v4重放：{result['score_replay_mismatches']}处评分字段差异。R270 Format与R269 Canonical 的完整输出token在{baseline_match}/24题完全一致。全部输入满足完整预算断言。",
    '', '## 关系与控制解释','',
    '四份真实本地SKILL.md：systematic-debugging、verification-before-completion、test-driven-development、mcp-builder，SHA256及文本随冻结清单保存。Relevant与Irrelevant仅依据作者事先提出的领域映射，逐题附理由；没有人工逐项审核。特别是调试和测试类规则可能跨领域适用，因此“Irrelevant”只是暂定名称。',
    'Structure保留相应Skill的标题，将正文替换成通用说明并尽量匹配字符长度；分词后并未匹配：预检平均约2925 token，而Relevant约2112 token。标题仍泄露领域语义，故Relevant与Structure差异不能单独归因于规则语义。各条件提示和输出token分布在上表，并逐题公开。None移除了格式指令；Format与四种参考文本条件使用相同提交指令。',
    '', '## 结论边界与下一步','',
    'R269已经用于查看这些题目的基线表现，R270仍属开发探索。不能按本轮成功题重新筛选主要分析样本，也不能据此证明模型–Skill适配性或独立泛化。若出现值得追踪的正向逐题转换，先经真实独立审核者完成关系与家族审核，再冻结全新任务和分析规则作确认性复验。90题旧审核包始终是开发集。',
    '', '原始输出、清单、逐题成功矩阵、评分重放和运行器均在R270证据包中。']
    (ROOT/'ROUND270_SKILL_UTILITY_FEASIBILITY_REPORT_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
