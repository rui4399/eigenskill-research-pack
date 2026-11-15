"""Summarize frozen development outputs only after full scoring replay passes."""
import json
from collections import Counter
from round171_real_projects import ROOT


def main():
    audit = json.loads((ROOT/'outputs/round184_audit.json').read_text())
    assert audit['audit_passed'] and audit['records'] == 90
    rows = [json.loads(s) for s in (ROOT/'outputs/round184_qwen25_development_matrix.jsonl').read_text().splitlines()]
    tasks = json.loads((ROOT/'data/round182_development_manifest.json').read_text())['tasks']
    by = {(r['task'], r['condition']): r for r in rows}
    conditions = ['none','systematic-debugging','verification-before-completion','property-based-testing','mcp-builder']
    lines = ['# R184：完整真实 Skill 的开发场景行为矩阵（2026-11-09）', '',
        '## 执行范围与协议', '',
        '本轮实际运行本地 Qwen2.5-1.5B-Instruct 预训练模型，BF16、无量化、贪心解码。18 个已有公开开发场景 × 5 条件 = 90 次生成；不是 90 个独立场景。四份参考均为冻结的完整 SKILL.md，不包含链接资源。无训练、权重编辑或激活干预。', '',
        '使用官方 chat template；逐条核对冻结预检的输入哈希、模板重建、token 数和原始输出解码，并在隔离环境重放全部评分。超长输入报错，没有静默截断。上下文预算 8192，生成上限 768 token。', '',
        f"实际提示范围：{min(r['prompt_tokens'] for r in rows)}–{max(r['prompt_tokens'] for r in rows)} token；生成预算耗尽 {sum(r['budget_reached'] for r in rows)}/90。审计通过，退出成功不等同于独立外部验证。", '',
        '## 条件汇总', '',
        '| 条件 | 严格通过/18 | 进入执行 | 静态/格式拒绝 | 执行后失败 | 相对 None 净变化 |',
        '|---|---:|---:|---:|---:|---:|']
    paired = {}
    for c in conditions:
        rs = [r for r in rows if r['condition']==c]
        success = sum(r['success'] for r in rs)
        executable = sum(r['execution'] is not None for r in rs)
        improved = sum(by[t['task'],c]['success'] and not by[t['task'],'none']['success'] for t in tasks)
        regressed = sum(not by[t['task'],c]['success'] and by[t['task'],'none']['success'] for t in tasks)
        paired[c] = dict(improved=improved,regressed=regressed)
        lines.append(f'| {c} | {success} | {executable} | {18-executable} | {executable-success} | {(improved-regressed)/18*100:+.1f} pp |')
    lines += ['', '进入执行只表示提交通过静态检查；严格通过要求回归执行 exit_code=0。失败包含提交协议问题及实际功能错误，不能统称能力退化。', '',
        '## 逐题结果', '', '| 场景 | 作者领域 | None | Debugging | Verification | Property | MCP |', '|---|---|---|---|---|---|---|']
    for t in tasks:
        cells=[]
        for c in conditions:
            r=by[t['task'],c]
            cells.append('通过' if r['success'] else ('执行失败' if r['execution'] is not None else '提交拒绝'))
        lines.append('| '+ ' | '.join([t['task'],t['domain']]+cells)+' |')
    errors = Counter(r['error'] for r in rows if r['error'])
    lines += ['', '## 提交拒绝与配对转换', '']
    lines += [f'- `{e}`：{n} 条。' for e,n in errors.items()]
    lines += ['', '相对同题 None，以下为严格评分的修复/损失计数；同一题的五个条件不作为独立样本。', '']
    lines += [f"- {c}：修复 {paired[c]['improved']}，损失 {paired[c]['regressed']}。" for c in conditions if c!='none']
    lines += ['', '## 研究解释与边界', '',
        '这是公开开发任务上的完整输入诊断。当前单模型、样本小、成功率低，且没有结构匹配控制。作者领域分组并非独立相关性审核；其他 Skill 只能称 Alternative，不能自动称 Wrong。零散正向记录不能证明 Skill 特异机制，也不能据此宣称完整文档损害能力。', '',
        '本轮没有构造新场景；开发场景仍为 18/96，校准 0/64，最终测试 0/256，独立关系审核 0。预检的五模型不等同于五模型已完成行为评测。本轮未完成正式 416 场景计划，也未开始 H3 预测或 H4 有效选择。', '',
        '下一步应在其他模型上保持任务、完整参考与评分器冻结进行横向比较，同时扩充语义独立的真实可执行场景。后续协议修改必须版本化并使用新的开发场景检验，不得事后清洗本轮失败输出并替换原始成绩。只有建立足够可执行率和稳定行为效应后，才能推进选择方法与内部机制。', '',
        '## 可核验文件', '',
        '- sources/round184_development_matrix.py：真实模型运行器。',
        '- sources/round184_audit.py：输入重建与全部评分重放。',
        '- outputs/round184_qwen25_development_matrix.jsonl：90 条完整输入、原始输出与执行记录。',
        '- outputs/round184_qwen25_development_matrix.manifest.json：运行前冻结清单。',
        '- outputs/round184_audit.json：审计及条件汇总。',
        '- outputs/round184_paired_summary.json：逐条件配对转换。', '']
    (ROOT/'outputs/round184_paired_summary.json').write_text(json.dumps(paired,indent=2)+'\n')
    report=ROOT/'ROUND184_DEVELOPMENT_MATRIX_2026-11-09.md'
    report.write_text('\n'.join(lines))
    print(report)


if __name__=='__main__':
    main()
