"""Audit actual generation calibration; rotations are not independent tasks."""
import hashlib
import json
from pathlib import Path
from collections import defaultdict

root = Path(__file__).resolve().parents[1]
files = [root / 'outputs' / n for n in [
    'round161_qwen3_generation64.jsonl',
    'round162_qwen25_generation64.jsonl',
    'round162_qwen35_generation64.jsonl',
    'round162_olmo_generation64.jsonl',
    'round162_smol_generation64.jsonl']]
results = []
suffixes = defaultdict(set)
for path in files:
    meta_path = path.with_suffix('.meta.json')
    if not meta_path.exists():
        continue  # An active partial stream is never counted as a completed run.
    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    rows = [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines()]
    assert len(rows) == meta['rows'] == 56
    assert meta['semantic_tasks'] == 2 and not meta['quantized']
    assert len({(r['task_id'], r['condition']) for r in rows}) == 56
    for row in rows:
        assert row['task_complete']
        assert row['prompt_tokens'] + row['max_new_tokens'] <= row['context_budget']
        assert row['context_budget'] <= row['model_context_capacity']
        prompt = row['prompt']
        start = prompt.index('Question: ')
        instruction = 'Return exactly one uppercase option letter, A, B, C, or D, and nothing else.'
        end = prompt.index(instruction, start) + len(instruction)
        suffix = prompt[start:end]
        assert hashlib.sha256(suffix.encode('utf-8')).hexdigest() == row['task_suffix_sha256']
        assert all(f'\n{k}. ' in suffix for k in 'ABCD')
        suffixes[row['task_id']].add(row['task_suffix_sha256'])
    groups = defaultdict(list)
    for row in rows:
        groups[row['condition']].append(row)
    result = dict(model=meta['model'], source=path.name,
                  sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  rows=len(rows), semantic_tasks=2,
                  peak_allocated_bytes=meta['peak_allocated_bytes'],
                  prompt_range=[min(r['prompt_tokens'] for r in rows), max(r['prompt_tokens'] for r in rows)],
                  conditions={c:dict(n=len(rs), strict_correct=sum(r['correct'] for r in rs),
                      answer_correct=sum(r['answer_correct'] for r in rs),
                      parseable=sum(r['parseable'] for r in rs),
                      eos=sum(r['ended_with_eos'] for r in rs),
                      exhausted=sum(r['generation_budget_exhausted'] for r in rs)) for c,rs in groups.items()})
    results.append(result)
assert all(len(hashes) == 1 for hashes in suffixes.values()), 'Task suffix differs across conditions/models'
(root / 'outputs/round162_protocol_audit.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
lines = ['# R162 跨家族实际生成协议校准', '',
    '本轮为历史任务上的协议校准，不是独立复现、Skill收益验证或真实代理执行基准。每模型只有2道语义原题、4种物理选项排列、7种条件，共56条记录。', '',
    '使用官方聊天模板、BF16、贪心实际生成、64 token预算；无量化、无训练、无权重或激活修改。所有已完成记录均通过完整输入与上下文预算检查，逐题任务后缀哈希跨条件和模型一致。', '',
    '表中为严格字母格式正确数 / 开头答案正确数；每格分母8。开头答案指标为辅助诊断，不能把违反格式的输出当作严格任务成功。', '',
    '|模型|None|Format|Rules|完整文档|Alternative|Length|Structure|',
    '|---|---|---|---|---|---|---|---|']
order = ['none','format','rules','full_document','alternative_document','length_control','structure_control']
for r in results:
    lines.append('|' + r['model'].split('/')[-1] + '|' + '|'.join(f"{r['conditions'][c]['strict_correct']}/{r['conditions'][c]['answer_correct']}" for c in order) + '|')
lines += ['', '## 完整性与限制', '']
for r in results:
    lines.append(f"- {r['model'].split('/')[-1]}：提示长度{r['prompt_range']}；EOS结束{sum(c['eos'] for c in r['conditions'].values())}/56；预算耗尽{sum(c['exhausted'] for c in r['conditions'].values())}/56；峰值张量分配{r['peak_allocated_bytes']/2**30:.2f} GiB（非总显存）。")
lines += ['', 'Length控制仅近似匹配长度；Structure控制保留粗略文档形状，尚未同时匹配长度。Alternative文档不能自动解释为与任务冲突。所有组复用旧题，不能据此估计泛化、显著性或家族优劣。', '',
    '四份真实Skill的SKILL.md快照和哈希已冻结于data/cross_family_skill_snapshots/manifest.json；链接资源未打包。目前生成实验只使用其中两份。', '',
    '五模型小样本统一校准已完成。下一步建立具有客观执行评分的独立场景开发集；先验证评分器及相关性标签，再扩大到预注册的校准/最终集。不得以选项排列或模板改写充当独立场景。', '',
    'R158撤回的长文档能力退化解释继续撤回。R159是旧题协议恢复，R160–R162是实际生成协议校准；它们不构成新的长文档干扰定论。', '',
    '逐题原始记录、模型元信息与本轮审计JSON保存在outputs目录；本报告由sources/round162_protocol_summary.py生成。']
(root / 'ROUND162_CROSS_FAMILY_PROTOCOL_2026-11-09.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print(json.dumps({'completed_models': len(results), 'rows': sum(r['rows'] for r in results)}, ensure_ascii=False))
