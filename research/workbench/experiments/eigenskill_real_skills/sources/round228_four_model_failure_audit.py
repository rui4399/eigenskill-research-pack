"""Read-only failure inventory; no execution, extraction changes or rescoring."""
import ast
import collections
import hashlib
import json
import re
from round215_failure_diagnostics import ROOT, MODELS, category

def markers(raw):
    match = re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*', raw, re.S)
    source = match.group(1) if match else raw
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return dict(ast_parseable=False)
    names = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id.startswith('__')})
    imports = sorted({a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names})
    return dict(ast_parseable=True,dunder_names=names,imports=imports,
                solution_attributes=sorted({n.attr for n in ast.walk(tree) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='solution'}))

def main():
    output={}
    report=['# R228：四模型冻结输出失败审计','','本轮只读取原始输出与已通过的审计，不调用模型、不运行生成代码、不改变历史评分。分类描述评分流程中的失败位置，不能直接解释模型能力或失败根因。','','|模型|记录|成功|静态拒绝|解析或容器拒绝|已执行但失败|预算到顶|','|---|---:|---:|---:|---:|---:|---:|']
    for model in MODELS+['Qwen3.5-0.8B']:
        path=ROOT/f'outputs/round191_{model}_control_behavior.jsonl'
        audit=json.loads((ROOT/f'outputs/round191_{model}_audit.json').read_text())
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert audit['audit_passed'] and digest==audit['raw_sha256']
        rows=[json.loads(line) for line in path.read_text().splitlines()]
        assert len(rows)==len({(r['task'],r['condition']) for r in rows})==220
        assert set(collections.Counter(r['condition'] for r in rows).values())=={22}
        details=[]; examples={}
        for line,row in enumerate(rows,1):
            cat=category(row)
            detail=dict(line=line,task=row['task'],condition=row['condition'],category=cat,
                        error=row['error'],budget_reached=row['budget_reached'],markers=markers(row['raw_output']))
            details.append(detail)
            if cat not in examples:
                examples[cat]=dict(**detail,raw_output=row['raw_output'],execution=row['execution'])
        counts=dict(collections.Counter(d['category'] for d in details))
        budget=sum(d['budget_reached'] for d in details)
        failed_execution=sum(v for k,v in counts.items() if k.startswith('execution_'))
        assert sum(counts.values())==220
        output[model]=dict(source=str(path),source_sha256=digest,counts=counts,budget_reached=budget,
                           records=details,representative_full_outputs=examples)
        report.append(f"|{model}|220|{counts.get('success',0)}|{counts.get('static_rejection',0)}|{counts.get('parse_or_container_rejection',0)}|{failed_execution}|{budget}|")
    report+=['','## 如何解释','','预算到顶是与结果分类重叠的标记，不能与各失败类别相加。AST 可解析仅说明语法成立，不代表安全检查通过或功能正确。双下划线名称、导入与 solution 属性仅是直接可核验的输出特征。','','评分器拒绝与功能缺陷可能同时存在。例如模型把公共测试复制进答案，引入 __name__，即使去掉这一拒绝触发点，也不能推定其核心函数已经修好。因此不能将所有拒绝记录等同于被评分器误杀的正确答案。','','R187 曾单独诊断 py 围栏别名；本轮没有重复放宽解析或重评分。若后续比较更清晰的任务展示，应另行冻结开发协议、保留本轮严格结果，并避免将新旧协议差异解释为 Skill 的因果效应。','','本轮材料是公开开发任务，四个完整模型不等于四个独立训练团队；不纳入仍在运行的 OLMo 部分结果，不用于最终留出集推断。每个失败类别的首条完整输出、执行错误、原始行号和文件 SHA256 保存于配套 JSON，可逐条核验。']
    (ROOT/'outputs/round228_four_model_failure_audit.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'ROUND228_FOUR_MODEL_FAILURE_AUDIT_2026-11-09.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    print(json.dumps({m:d['counts'] for m,d in output.items()}))

if __name__=='__main__':main()
