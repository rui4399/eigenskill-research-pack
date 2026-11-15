"""Joint completed paired diagnostic; validate integrated preflight artifacts."""
import hashlib
import json
from round171_real_projects import ROOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    models=['Qwen3.5-0.8B','SmolLM2-1.7B-Instruct']
    analyses={}
    for model in models:
        path=ROOT/f'outputs/round234_{model}_paired_protocol_analysis.json'
        data=json.loads(path.read_text())
        assert data['raw_sha256']==digest(ROOT/f'outputs/round231_{model}_paired_protocol.jsonl')
        assert data['records']==80 and data['semantic_tasks']==4
        analyses[model]=data
    manifest_path=ROOT/'data/round238_development_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    gate=json.loads((ROOT/'outputs/round238_expanded_preflight.json').read_text())
    packet=json.loads((ROOT/'data/round238_relation_review/review_packet.json').read_text())
    families=json.loads((ROOT/'data/round238_candidate_scenario_families.json').read_text())
    assert gate['manifest_sha256']==packet['manifest_sha256']==families['source_sha256']==digest(manifest_path)
    assert len(manifest['tasks'])==74 and len(packet['rows'])==296
    assert len(gate['rows'])==len({(r['model'],r['task'],r['condition']) for r in gate['rows']})==3700
    assert all(r['complete_input'] and r['prompt_tokens']+r['max_new_tokens']<=r['context_budget'] for r in gate['rows'])
    assert all(r['status']=='pending' and r['reviewer_id'] is None and r['relation'] is None for r in packet['rows'])
    assert {r['task'] for r in families['assignments']}=={r['task'] for r in manifest['tasks']}
    payload=dict(models=analyses,records=160,semantic_tasks=4,preflight_records=3700,
        tasks=74,candidate_families=families['candidate_families'],pending_relations=296,
        integration_manifest_sha256=digest(manifest_path),scope='public development diagnostics, not independent replication')
    out=ROOT/'outputs/round239_joint_protocol_diagnostic.json'
    report=ROOT/'ROUND239_JOINT_PROTOCOL_DIAGNOSTIC_2026-11-09.md'
    assert not out.exists() and not report.exists()
    out.write_text(json.dumps(payload,indent=2)+'\n')
    lines=['# R239：双模型配对协议诊断与74任务整合核验','','两个真实BF16模型各80条输出均已完整分析。修订仅去除四道公开开发题中的操作指令冲突；没有重新评分、筛除失败或测试集独立复现。','',
        '|模型|原始成功/40|修订成功/40|原始执行记录|修订执行记录|原始/修订输出预算命中|','|---|---:|---:|---:|---:|---:|']
    for model,data in analyses.items():
        counts={v:sum(n for k,n in data['failure_stages'][v].items() if k.startswith('execution_')) for v in ('original','revised')}
        total={v:sum(r[v] for r in data['per_condition'].values()) for v in ('original','revised')}
        hits=data['output_budget_hits']
        lines.append(f"|{model}|{total['original']}|{total['revised']}|{counts['original']}|{counts['revised']}|{hits.get('original',0)}/{hits.get('revised',0)}|")
    lines+=['','## 研究判断','','去除操作冲突没有恢复这四道题的成功率。更多输出进入执行仍不代表修复成功；当前零点效应使这批题无法有效区分Skill收益。不能从这里推出所有Skills无效或两个模型缺少对应能力。','',
        'SmolLM2无Skill修订示例：tenant-cache复制测试并引用未定义solution；retry-budget输出多个代码块；page-offset和money-rounding虽可执行，但保留原始错误实现。这支持继续检查提交边界和是否真正修改目标函数，而非仅放宽提取器。','',
        '下一项协议开发比较应预先固定在同一批公开题：保持验收测试不变，比较当前源码/测试展示与清晰分隔的待修复源码/只读验收材料。不得去掉失败题或事后抽取有利代码。此比较仍是开发诊断，不得充当新测试集。','',
        '## 数据整合核验','','74任务、十条件、五模型共3700组CPU输入预检逐项通过：完整正文与官方聊天模板，提示长度加768预算不超过上下文。模型回答生成0条。旧70任务未改。296关系待独立审查；50个保守候选族不是50个已认证独立场景。校准0/64、最终0/256，仍未达到长期计划数据要求。','',
        '本报告没有直接恢复R63/R64的Full/Rules/Length比较，也不能用于恢复已撤回的长Skill损害结论。','',
        '整合清单 SHA256：'+payload['integration_manifest_sha256']]
    report.write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(records=160,semantic_tasks=4,preflight=3700,tasks=74,pending_relations=296)))


if __name__=='__main__':main()
