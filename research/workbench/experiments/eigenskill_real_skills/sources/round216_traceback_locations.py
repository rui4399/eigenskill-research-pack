"""Read-only traceback location accounting; no execution or answer modification."""
import collections
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ['SmolLM2-1.7B-Instruct', 'Qwen2.5-1.5B-Instruct', 'Qwen3-0.6B']

def locate(row):
    if row['success']:
        return 'success'
    execution = row['execution']
    if execution is None:
        return 'before_execution'
    if execution.get('timeout'):
        return 'timeout'
    frames = re.findall(r'File "(/work/[^\"]+)", line (\d+)', execution.get('stderr', ''))
    if not frames:
        return 'no_work_frame'
    filename = frames[-1][0]
    return 'solution_innermost' if filename == '/work/solution.py' else 'tests_innermost' if filename == '/work/tests.py' else 'other_work_frame'

def main():
    results = {}
    report = ['# R216：冻结结果的异常位置诊断', '',
        '本轮不调用模型、不运行生成代码、不修改评分。只定位已审计 stderr 中最后一个 /work/ 堆栈帧；这不是根因判定，也不等同于顶层导入失败计数。测试调用函数内部出错也可能以 solution.py 为最深帧。', '',
        '|模型|执行前拒绝|solution.py 最深工作帧|tests.py 最深工作帧|成功|其他|',
        '|---|---:|---:|---:|---:|---:|']
    for model in MODELS:
        raw = ROOT / f'outputs/round191_{model}_control_behavior.jsonl'
        audit = json.loads((ROOT / f'outputs/round191_{model}_audit.json').read_text())
        digest = hashlib.sha256(raw.read_bytes()).hexdigest()
        assert audit['audit_passed'] and digest == audit['raw_sha256']
        rows = [json.loads(line) for line in raw.read_text().splitlines()]
        assert len(rows) == 220 and len({(r['task'], r['condition']) for r in rows}) == 220
        counts = collections.Counter(locate(r) for r in rows)
        examples = {}
        for row in rows:
            label = locate(row)
            if label not in examples:
                examples[label] = dict(task=row['task'], condition=row['condition'],
                    raw_output=row['raw_output'], error=row['error'], execution=row['execution'])
        by_condition = {c: dict(collections.Counter(locate(r) for r in rows if r['condition'] == c)) for c in dict.fromkeys(r['condition'] for r in rows)}
        results[model] = dict(raw_sha256=digest, counts=dict(counts), by_condition=by_condition, examples=examples)
        other = sum(v for k, v in counts.items() if k not in {'before_execution', 'solution_innermost', 'tests_innermost', 'success'})
        report.append(f"|{model}|{counts['before_execution']}|{counts['solution_innermost']}|{counts['tests_innermost']}|{counts['success']}|{other}|")
    report += ['', '## 解释边界', '',
        '公开测试被放进提示，部分输出出现测试调用或文件标签；这些是值得检查的协议遵循问题。计数不能证明所有失败均由测试复制导致，不能据此自动清洗答案或改写原始成功率。', '',
        '不同 Skill 条件之间的执行入口差异可能同时包含格式遵循、静态限制和功能实现差异。应保留端到端成功率为主指标；进入执行后的成功比例只能作选择后的描述指标，不能代替公平的条件比较。', '',
        '当前五模型队列继续使用冻结协议。后续如验证更明确的文件边界展示，需另立开发协议、保持任务语义与测试不变、所有条件一致处理并重新预检，不将新结果混入本批。', '',
        '复核用完整代表输出及 stderr 保存在 outputs/round216_traceback_locations.json。代表例按文件顺序取每类首条，不代表随机抽样或全量人工审核。']
    (ROOT / 'outputs/round216_traceback_locations.json').write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (ROOT / 'ROUND216_TRACEBACK_LOCATIONS_2026-11-09.md').write_text('\n'.join(report) + '\n', encoding='utf-8')
    print(json.dumps({m: v['counts'] for m, v in results.items()}))

if __name__ == '__main__':
    main()
