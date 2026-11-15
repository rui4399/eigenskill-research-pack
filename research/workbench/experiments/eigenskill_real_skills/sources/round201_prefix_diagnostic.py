"""Read-only diagnostic of a byte-frozen live-run prefix; no regrading."""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    source = ROOT / 'outputs/round191_SmolLM2-1.7B-Instruct_control_behavior.jsonl'
    data = source.read_bytes()
    end = data.rfind(b'\n') + 1
    prefix = data[:end]
    rows = [json.loads(line) for line in prefix.splitlines()]
    categories = collections.Counter()
    examples = {}
    for row in rows:
        execution = row.get('execution')
        if row.get('error'):
            category = 'syntax_rejection' if ('syntax' in row['error'] or 'unterminated' in row['error']) else 'static_or_other_rejection'
        elif execution is None:
            category = 'no_execution_record'
        elif row['success']:
            category = 'strict_success'
        elif execution.get('timeout'):
            category = 'execution_timeout'
        else:
            category = 'execution_failure'
        categories[category] += 1
        examples.setdefault(category, dict(task=row['task'], condition=row['condition'],
            error=row.get('error'), execution=execution, output_excerpt=row['raw_output'][:1200]))
    result = dict(source=str(source), prefix_bytes=len(prefix), ignored_incomplete_bytes=len(data)-end,
        prefix_sha256=hashlib.sha256(prefix).hexdigest(), records=len(rows), expected_records=220,
        complete=len(rows)==220, categories=dict(categories),
        output_budget_reached=sum(bool(r['budget_reached']) for r in rows), examples=examples,
        scope='Ordered public-development prefix; descriptive only. No condition effect inference, score changes, or generated-code execution.')
    output=ROOT/'outputs/round201_prefix_diagnostic.json'
    output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    lines=['# R201：运行中输出失败类型诊断','',
        f'冻结读取 R191 的前 {len(rows)}/220 条完整记录；快照 SHA256：`{result["prefix_sha256"]}`。',
        '这是按固定任务与条件顺序生成的公开开发集前缀，不能据此比较 Skill 收益；原始评分和运行中脚本均未修改。','',
        '|记录类别|数量|','|---|---:|']
    lines += [f'|{k}|{v}|' for k,v in sorted(categories.items())]
    lines += ['',f'触及768 token输出上限：{result["output_budget_reached"]}条。此计数与失败类别可能重叠。',
        '', '语法拒绝、静态限制拒绝与实际执行失败需要分别解释；通过语法检查也不代表功能正确。',
        '本轮仅使用已记录的执行结果，不重新执行生成代码，不放宽输出契约。完整批次结束后仍须进行输入重建、哈希核验和隔离评分回放，再做任务级配对分析。']
    (ROOT/'ROUND201_PREFIX_DIAGNOSTIC_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='examples'},ensure_ascii=False))

if __name__=='__main__':
    main()
