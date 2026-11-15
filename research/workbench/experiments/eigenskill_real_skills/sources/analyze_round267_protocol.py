"""Describe authored interface calibration; never alter frozen historical scores."""
import json,ast
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
metrics=['format_valid','execution_entered','execution_success','hidden_pass']
results={}
lines=['# R267：提交接口校准实验','',
'本轮使用16道作者新编校准候选题，四个暂定领域各4题；未经独立语义审核。测试不提供给模型，但向研究者公开，不是外部私有基准。',
'','两接口改变了提交指令，因此差异不能解释为纯格式因果效应。本轮没有加载 Skills，不检验 Skill 收益。无训练、量化、权重编辑或激活干预。',
'','执行成功在此专指隔离环境中成功导入 solution.py；功能成功要求全部验收断言通过。执行入口表示已调用隔离执行器。格式有效包括静态政策检查。所有比例均使用全部16题为分母。',
'','|模型|接口|格式有效|进入执行|成功导入|验收通过|生成预算耗尽|',
'|---|---|---:|---:|---:|---:|---:|']
for model in ['Qwen3.5-0.8B','OLMo-2-0425-1B-Instruct']:
    path=ROOT/f'outputs/round267_{model}_protocol_calibration.jsonl'
    rows=[json.loads(x) for x in path.read_text().splitlines()]
    assert len(rows)==32 and len({(r['task'],r['interface']) for r in rows})==32
    assert all(r['prompt_tokens']+768<=r['context_budget'] for r in rows)
    summary={}
    for interface in ['strict','canonical']:
        group=[r for r in rows if r['interface']==interface]
        summary[interface]={k:sum(r[k] for r in group) for k in metrics}
        summary[interface]['budget_reached']=sum(r['budget_reached'] for r in group)
        lines.append('|'+model+'|'+interface+'|'+'|'.join(f'{summary[interface][k]}/16' for k in metrics+['budget_reached'])+'|')
    by={(r['task'],r['interface']):r for r in rows}
    transitions=Counter(f'{int(by[t,"strict"]["hidden_pass"])}->{int(by[t,"canonical"]["hidden_pass"])}' for t in {r['task'] for r in rows})
    manifest=json.loads((ROOT/'data/round267_protocol_calibration_v2.json').read_text())
    domains={t['task']:t['domain'] for t in manifest['tasks']}
    domain_counts={d:{i:sum(r['hidden_pass'] for r in rows if domains[r['task']]==d and r['interface']==i) for i in ['strict','canonical']} for d in sorted(set(domains.values()))}
    rejected_raw_ast=0
    for r in rows:
        if r['interface']=='canonical' and not r['format_valid']:
            try:ast.parse(r['raw_output'])
            except SyntaxError:pass
            else:rejected_raw_ast+=1
    results[model]=dict(metrics=summary,paired_hidden_transitions=dict(transitions),domain_hidden_success_out_of_four=domain_counts,canonical_rejected_outputs_raw_ast_parseable=rejected_raw_ast,records=32,prompt_tokens_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)])
lines+=['','## 结果解读','']
for model,res in results.items():
    s,c=res['metrics']['strict'],res['metrics']['canonical']
    lines.append(f"- {model}：进入执行 {s['execution_entered']}/16 → {c['execution_entered']}/16；验收通过 {s['hidden_pass']}/16 → {c['hidden_pass']}/16。接口增益与功能收益分别报告，不能把执行率改善等同于任务能力提高。")
    lines.append(f"  Canonical拒绝中，原始全文可被Python AST解析的有{res['canonical_rejected_outputs_raw_ast_parseable']}条；这只是只读语法诊断，不追加执行、不改冻结分数。")
lines+=['','目前不根据16题选择最终接口，也不宣称已通过跨场景可测量性门槛。下一批必须考虑Canonical接纳集合未包含原始源码这一设计限制；若修改，应另立协议版本并在新任务上冻结验证。',
'','## 配对转换','',json.dumps(results,ensure_ascii=False,indent=2),'',
'## 证据边界与下一步','',
'这是接口可测量性校准，不是确证性独立复现。16题简单函数题不能代表复杂项目修复；四个领域标签也不代表已证明需要对应 Skill。不会把两接口或同题重复视为独立语义样本。',
'',
'下一步先由两名独立、对模型结果盲法的审核者审核任务语义与任务–Skill 关系。现有90题保留开发集属性。接口必须在新验证批次之前固定，不根据新测试表现修改提取器。若简单题接近满分，应使用独立的中等难度项目任务重新校准，避免天花板效应；若功能成功仍近零，则继续排查可测量性，不扩大旧矩阵。',
'',
'Canonical 只确定性提取恰好一个完整 Python 围栏，允许围栏外解释；不修复语法，不选择多个代码块。Strict沿用原始源代码/单完整围栏规则。二者共用静态限制和现有 Linux 命名空间执行器；执行器不是安全认证。',
'',
'R251成绩保持冻结。旧780条 OLMo 输出的只读诊断复核为：5条曾进入执行，578条单围栏语法可解析且有围栏外文字，114条单围栏语法错误，83条其他。语法有效不代表安全或功能正确。',
'',
'v1清单来自首次依赖失败前的草稿，仅保留追溯；本轮实际使用v2。原始输出、生成token、完整提示、预算、清单SHA及生成计数均保存在 outputs 中。']
(ROOT/'outputs/round267_protocol_summary.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
(ROOT/'ROUND267_PROTOCOL_CALIBRATION_REPORT_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps(results))
