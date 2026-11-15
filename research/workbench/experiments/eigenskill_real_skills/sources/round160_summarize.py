import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
lines = ['# R160：完整文档与实际生成协议校准', '',
    '这是历史题库前2道语义原题、每题4种物理排列的小批协议检查，不是独立复现。BF16，无量化，无训练，无权重修改。', '',
    '使用官方聊天模板，完整文档不截断。主指标严格要求输出单字母；另列开头字母诊断，不能将后者包装成严格指令成功率。生成预算8 token，达到预算的长回答可能未结束，因此本轮不用于判断自由生成任务成功。', '',
    '|模型|条件|严格正确/8|严格可解析/8|开头字母正确/8|最大提示token|',
    '|---|---|---:|---:|---:|---:|']
for path in sorted((root / 'outputs').glob('round160_*_generation_smoke.jsonl')):
    rows = [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()]
    assert len(rows) == 48
    for condition in dict.fromkeys(r['condition'] for r in rows):
        group = [r for r in rows if r['condition'] == condition]
        prefix_correct = 0
        for r in group:
            m = re.match(r'^\s*([ABCD])(?:\s|[.)]|$)', r['output'])
            prefix_correct += bool(m and m.group(1) == r['gold'])
            assert r['prompt_tokens'] + 8 <= r['context_budget']
        lines.append(f'|{path.stem}|{condition}|{sum(r["correct"] for r in group)}|{sum(r["parseable"] for r in group)}|{prefix_correct}|{max(r["prompt_tokens"] for r in group)}|')
lines += ['', '## 解释边界与后续', '',
    'R159已修复输入截断，但沿用了选项全文平均概率评分，且Full只是450 token摘录。不能把它视为实际字母生成的完整文档能力评测。R160将这些协议因素显式分开。', '',
    '当前完整文档与Alternative使用锁定的Superpowers 7.0.1本地文件，来源路径及SHA256见每模型meta文件。Length-control按模型token长度构造；Structure-control仅粗略保留Markdown形状，长度未严格匹配，不能独立识别结构因果效应。', '',
    '下一步先冻结输出解析规则和足够的生成预算，增加None及长度与结构联合匹配控制，在开发校准题检查格式遵从。之后完成跨家族模型校准和独立任务冻结，再进行大规模行为比较。不得由本轮2题推断模型适配或Skill特异性。', '',
    '已通过无需认证的官方Hugging Face元数据查询确认OLMo-2-0425-1B-Instruct及SmolLM2-1.7B-Instruct仓库可访问；尚未下载或运行这两个模型。']
(root / 'ROUND160_GENERATION_PROTOCOL_CALIBRATION_2026-11-08.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
print('\n'.join(lines))
