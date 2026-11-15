"""Read-only diagnostics of audited frozen outcomes; never repairs or rescores."""
import collections,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODELS=['SmolLM2-1.7B-Instruct','Qwen2.5-1.5B-Instruct','Qwen3-0.6B']
def category(row):
    if row['success']:return 'success'
    e=row['execution']
    if e is None:
        return 'static_rejection' if row['error'] in ['import not allowed','name not allowed','private attribute not allowed'] else 'parse_or_container_rejection'
    if e.get('timeout'):return 'execution_timeout'
    lines=e.get('stderr','').strip().splitlines()
    match=re.match(r'([A-Za-z_][A-Za-z_0-9]*(?:Error|Exception))(?::|$)',lines[-1] if lines else '')
    return 'execution_'+match.group(1) if match else 'execution_other_failure'
def main():
    output={};report=['# R215：已审计输出的失败诊断','','只读取已冻结的评分结果，不提取修复代码、不放宽解析、不重新评分。异常名称只描述失败位置，不等于根因解释。预算耗尽与测试代码痕迹为可重叠辅助标记。','','|模型|条件|结果分类及数量|预算耗尽|solution 自引用痕迹|','|---|---|---|---:|---:|']
    for model in MODELS:
        path=ROOT/f'outputs/round191_{model}_control_behavior.jsonl'
        audit=json.loads((ROOT/f'outputs/round191_{model}_audit.json').read_text())
        assert audit['audit_passed'] and hashlib.sha256(path.read_bytes()).hexdigest()==audit['raw_sha256']
        rows=[json.loads(x) for x in path.read_text().splitlines()]
        assert len(rows)==220
        details=[];summary={}
        for row in rows:
            details.append(dict(task=row['task'],condition=row['condition'],category=category(row),budget_reached=row['budget_reached'],solution_self_reference='solution.' in row['raw_output']))
        for condition in dict.fromkeys(x['condition'] for x in rows):
            subset=[x for x in details if x['condition']==condition]
            counts=dict(collections.Counter(x['category'] for x in subset));assert sum(counts.values())==22
            budget=sum(x['budget_reached'] for x in subset);selfref=sum(x['solution_self_reference'] for x in subset)
            summary[condition]=dict(categories=counts,budget_reached=budget,solution_self_reference=selfref)
            report.append(f'|{model}|{condition}|{counts}|{budget}|{selfref}|')
        output[model]=dict(raw_sha256=audit['raw_sha256'],summary=summary,records=details)
    report+=['','solution. 字符串仅为输出中可能混入测试调用的提示，可能出现在注释等位置，不是已人工确认的错误。执行入口不表示代码具备功能正确性；AssertionError 可能发生在导入或测试阶段。本诊断不能把语法拒绝全部归因于格式，也不能据此声称 Skill 导致能力下降。','', '下一步在五模型完成后，对照逐题原始输出分析代表性失败；如需改变任务展示或输出协议，单独冻结新开发实验，不覆盖历史结果。']
    (ROOT/'outputs/round215_failure_diagnostics.json').write_text(json.dumps(output,indent=2)+'\n')
    (ROOT/'ROUND215_FAILURE_DIAGNOSTICS_2026-11-09.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print(json.dumps({m:dict(collections.Counter(x['category'] for x in d['records'])) for m,d in output.items()}))
if __name__=='__main__':main()
