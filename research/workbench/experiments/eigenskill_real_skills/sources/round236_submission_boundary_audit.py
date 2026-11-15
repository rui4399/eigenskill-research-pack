"""Read-only structural audit of complete paired outputs; never rescore."""
import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inspect(row):
    raw = row['raw_output']
    match = re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*', raw, re.S)
    source = match.group(1) if match else raw
    result = dict(task=row['task'], condition=row['condition'], version=row['version'],
                  success=row['success'], parseable=False)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return result
    result['parseable'] = True
    result['module_assertions'] = sum(isinstance(n, ast.Assert) for n in tree.body)
    result['all_assertions'] = sum(isinstance(n, ast.Assert) for n in ast.walk(tree))
    result['solution_namespace_references'] = sum(
        isinstance(n, ast.Name) and n.id == 'solution' for n in ast.walk(tree))
    result['defined_functions'] = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    stderr = (row.get('execution') or {}).get('stderr', '')
    frames = re.findall(r'File "(/work/(?:solution|tests)\.py)", line (\d+), in ([^\n]+)', stderr)
    result['last_work_frame'] = dict(file=frames[-1][0], line=int(frames[-1][1]), function=frames[-1][2]) if frames else None
    result['exception_tail'] = stderr.strip().splitlines()[-1] if stderr.strip() else None
    return result


def main():
    raw = ROOT/'outputs/round231_Qwen3.5-0.8B_paired_protocol.jsonl'
    rows = [json.loads(s) for s in raw.read_text().splitlines()]
    assert len(rows) == 80
    assert len({(r['task'], r['condition'], r['version']) for r in rows}) == 80
    records = [inspect(r) for r in rows]
    summary = {}
    for version in ('original', 'revised'):
        group = [r for r in records if r['version'] == version]
        summary[version] = dict(records=len(group), parseable=sum(r['parseable'] for r in group),
            module_assertions_present=sum(r.get('module_assertions', 0) > 0 for r in group),
            solution_namespace_present=sum(r.get('solution_namespace_references', 0) > 0 for r in group),
            terminal_work_frame=dict(Counter(
                (r.get('last_work_frame') or {}).get('file', 'none') for r in group)))
    payload = dict(raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(), summary=summary,
        records=records, model_generations=0, reexecutions=0, rescoring=False,
        limitations=['AST flags are descriptive, not proof of copying or causal failure attribution.',
                     'An assertion may be legitimate defensive code; no flag changes the grade.',
                     'Only four public semantic tasks; repeated conditions are not independent samples.'])
    out = ROOT/'outputs/round236_submission_boundary_audit.json'
    report = ROOT/'ROUND236_SUBMISSION_BOUNDARY_AUDIT_2026-11-09.md'
    assert not out.exists() and not report.exists()
    out.write_text(json.dumps(payload, indent=2)+'\n')
    lines = ['# R236：提交源码与测试边界诊断', '',
        '对已完成 Qwen3.5-0.8B 的80条输出进行只读 AST 与历史 traceback 检查。不重新执行、不重新评分、不删除失败。', '',
        '|版本|记录|可解析源码|含模块级断言|引用 solution 名称|', '|---|---:|---:|---:|---:|']
    for v, s in summary.items():
        lines.append(f"|{v}|{s['records']}|{s['parseable']}|{s['module_assertions_present']}|{s['solution_namespace_present']}|")
    lines += ['', '## 如何解释', '',
        '模块级断言与 solution 名称引用是测试内容混入提交的候选标记，并不自动证明复制，也不是新的扣分标准。合法防御断言同样可能触发标记。', '',
        '逐条保留最后一个 /work 栈帧及异常末行，区分提交导入期间失败与外部验收调用失败；这只是失败位置描述，不能据此估计移除测试代码后的反事实成功率。', '',
        '已检查的 tenant-cache 示例中，模型定义 fetch 并直接调用，却没有定义 cache；同时 cache_key 仍返回 resource。仅移除自带断言也不足以修复跨租户污染。', '',
        '下一步先等待 SmolLM2 原批次完成，再比较相同四道公开题的配对变化。如需改变测试展示方式，必须另立开发协议版本，冻结旧输出，并在运行前固定比较；不得通过清洗旧生成宣称能力恢复。', '',
        '80条记录仅涉及4道公开语义原题；不能支持独立复现、Skill 总体无效或机制结论。', '',
        '原始输出 SHA256：'+payload['raw_sha256']]
    report.write_text('\n'.join(lines)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
