"""Read-only literal output-copy diagnostic; never changes grading."""
import hashlib
import json
from collections import defaultdict
from round171_real_projects import ROOT


def main():
    source = ROOT/'outputs/round191_SmolLM2-1.7B-Instruct_control_behavior.jsonl'
    blob = source.read_bytes()
    audit = json.loads((ROOT/'outputs/round191_SmolLM2-1.7B-Instruct_audit.json').read_text())
    rows = [json.loads(line) for line in blob.decode().splitlines()]
    assert len(rows) == 220
    assert len({(r['task'], r['condition']) for r in rows}) == 220
    assert audit['audit_passed'] is True
    assert audit['records'] == len(rows)
    assert audit['raw_sha256'] == hashlib.sha256(blob).hexdigest()
    summary = defaultdict(lambda: dict(records=0, success=0, rejected=0,
                                      copied_heading=0, copied_loader_reference=0,
                                      rejected_with_heading=0))
    details = []
    for r in rows:
        raw = r['raw_output']
        heading = 'Public assertions (not solution.py):' in raw
        loader = 'solution.' in raw
        rejected = r['execution'] is None
        item = summary[r['condition']]
        for key, value in dict(records=1, success=r['success'], rejected=rejected,
                               copied_heading=heading, copied_loader_reference=loader,
                               rejected_with_heading=rejected and heading).items():
            item[key] += int(value)
        if heading or loader:
            details.append(dict(task=r['task'], condition=r['condition'],
                                copied_heading=heading, copied_loader_reference=loader,
                                rejected=rejected, error=r['error'], success=r['success']))
    result = dict(model=rows[0]['model'], source_sha256=hashlib.sha256(blob).hexdigest(),
                  scope='literal markers only; not causal attribution; strict scores unchanged',
                  summary=dict(summary), marked_rows=details)
    target = ROOT/'outputs/round207_output_copy_diagnostic.json'
    text = json.dumps(result, ensure_ascii=False, indent=2)+'\n'
    if target.exists():
        assert target.read_text(encoding='utf-8') == text
    else:
        target.write_text(text, encoding='utf-8')
    lines = ['# R207：SmolLM2 输出复制标记诊断', '',
             '只读取已完成的220条公开开发记录，不重评分、不修改冻结输入。', '',
             '| 条件 | 记录 | 严格成功 | 执行前拒绝 | 复制测试标题 | 含solution. | 标题且拒绝 |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for name, s in summary.items():
        lines.append('| '+name+' | '+' | '.join(str(v) for v in s.values())+' |')
    lines += ['', '“复制测试标题”是原始输出含完整字面标题；“含solution.”只是模块引用标记，不能一律判为错误。两列可能重叠。',
              '这些统计显示输出契约失败的候选表现，不能证明Skill引起复制，也不能把删除这些内容后的潜在答案算作成功。',
              '每条件只有22道公开开发场景，没有独立最终测试；保留原严格评分和全部原始输出。',
              '', '原始文件SHA256：`'+result['source_sha256']+'`。逐条标记见outputs/round207_output_copy_diagnostic.json。']
    report = ROOT/'ROUND207_OUTPUT_COPY_DIAGNOSTIC_2026-11-09.md'
    content = '\n'.join(lines)+'\n'
    if report.exists():
        assert report.read_text(encoding='utf-8') == content
    else:
        report.write_text(content, encoding='utf-8')
    print(json.dumps(result['summary'], ensure_ascii=False))


if __name__ == '__main__':
    main()
