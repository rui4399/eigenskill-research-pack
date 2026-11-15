"""Read-only AST markers on completed R240 outputs; never rescore."""
import ast
import hashlib
import json
from collections import Counter
from round171_real_projects import ROOT
from round215_failure_diagnostics import category


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def markers(text):
    # This auxiliary parser deliberately accepts only raw source or a single fence.
    # Its classifications never replace the frozen grader or its success flag.
    text = text.strip()
    if text.startswith('```'):
        lines = text.splitlines()
        if len(lines) < 3 or lines[-1].strip() != '```' or text.count('```') != 2:
            return dict(auxiliary_parse=False)
        text = '\n'.join(lines[1:-1])
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return dict(auxiliary_parse=False)
    return dict(auxiliary_parse=True,
        module_assertions=sum(isinstance(n, ast.Assert) for n in tree.body),
        solution_name=any(isinstance(n, ast.Name) and n.id == 'solution' for n in ast.walk(tree)),
        functions=[n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))])


def main():
    models = ['Qwen3.5-0.8B', 'SmolLM2-1.7B-Instruct']
    output = {}
    for model in models:
        raw = ROOT/f'outputs/round240_{model}_paired_protocol.jsonl'
        audit = json.loads((ROOT/f'outputs/round241_{model}_paired_protocol_analysis.json').read_text())
        assert audit['records'] == 80 and audit['raw_sha256'] == digest(raw)
        rows = [json.loads(line) for line in raw.read_text().splitlines()]
        assert len(rows) == len({(r['task'], r['condition'], r['version']) for r in rows}) == 80
        details = [dict(task=r['task'], condition=r['condition'], version=r['version'],
            success=r['success'], stage=category(r), budget_reached=r['budget_reached'],
            **markers(r['raw_output'])) for r in rows]
        summary = {}
        for version in ['current', 'boundary']:
            group = [r for r in details if r['version'] == version]
            summary[version] = dict(records=len(group), success=sum(r['success'] for r in group),
                parsed=sum(r['auxiliary_parse'] for r in group),
                module_assertions=sum(r.get('module_assertions', 0) > 0 for r in group),
                solution_name=sum(r.get('solution_name', False) for r in group),
                budget_reached=sum(r['budget_reached'] for r in group),
                stages=dict(Counter(r['stage'] for r in group)))
        output[model] = dict(raw_sha256=digest(raw), summary=summary, details=details)
    out = ROOT/'outputs/round244_boundary_output_audit.json'
    report = ROOT/'ROUND244_BOUNDARY_OUTPUT_AUDIT_2026-11-09.md'
    assert not out.exists() and not report.exists()
    lines = ['# R244：提交边界双模型只读输出审查', '',
        '两模型共160条真实BF16生成记录，已通过R241完整批次核验。仅四道公开语义原题；重复条件不是独立样本。不重新评分、不提取有利代码、不改变历史失败。', '',
        '|模型|展示|通过/40|辅助AST可解析|含模块级断言|含solution名称|预算命中|',
        '|---|---|---:|---:|---:|---:|---:|']
    for model, data in output.items():
        for version, s in data['summary'].items():
            lines.append(f"|{model}|{version}|{s['success']}|{s['parsed']}|{s['module_assertions']}|{s['solution_name']}|{s['budget_reached']}|")
    lines += ['', '辅助AST只接受纯代码或单个围栏；与冻结提取器口径可能不同，不得替代原评分。模块级断言与solution名称仅是可复核标记，不证明复制或根因。名称也可能出现在合法代码中。预算命中与其他标记可以重叠。', '',
        '下一步应在公开开发集核验不同任务接口的可执行性与客观成功率；不得用宽松抽取补救失败，或将四题开发诊断当成总体Skill效应。独立适用性与场景族审核仍未完成。本文不能恢复已撤回的长Skill损害解释。']
    out.write_text(json.dumps(output, indent=2)+'\n')
    report.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(json.dumps({m: d['summary'] for m, d in output.items()}))


if __name__ == '__main__':
    main()
