import json
import numpy as np
from pathlib import Path

ROOT = Path('/mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills')
OUT = ROOT / 'outputs'
FILES = {
    'Qwen3.5-0.8B': 'round136_qwen35_patch96',
    'Qwen3-0.6B': 'round138_qwen3_patch96',
    'Qwen2.5-1.5B': 'round140_qwen25_patch96',
}

all_results = {}
for model, filename in FILES.items():
    rows = [json.loads(line) for line in (OUT / filename).read_text(encoding='utf-8').splitlines()]
    task_ids = sorted({row['task_id'] for row in rows})
    by = {(row['task_id'], row['intervention']): row for row in rows}
    result = {'n_tasks': len(task_ids), 'counts': {}, 'effects': {}}
    for name in ['baseline', 'full_source', 'wrong_source', 'random_equal_norm']:
        result['counts'][name] = sum(by[(task, name)]['correct'] for task in task_ids)
    for name in ['full_source', 'wrong_source', 'random_equal_norm']:
        delta = np.array([
            int(by[(task, name)]['correct']) - int(by[(task, 'baseline')]['correct'])
            for task in task_ids
        ], dtype=float)
        rng = np.random.default_rng(20261108)
        bootstrap = np.array([
            delta[rng.integers(0, len(delta), len(delta))].mean()
            for _ in range(20000)
        ])
        result['effects'][name] = {
            'pp': float(delta.mean() * 100),
            'improved': int((delta > 0).sum()),
            'hurt': int((delta < 0).sum()),
            'ci': [float(value * 100) for value in np.quantile(bootstrap, [0.025, 0.975])],
        }
    all_results[model] = result

markdown = [
    '# 第 18 轮：三模型 layer 23 激活替换比较（2026-11-08）',
    '',
    '## 1. 实验目的',
    '',
    '在同一份 96 题、同一组真实 Skills、同一提示协议下，比较把同题的 Full Skill 或 Wrong Skill 条件在 layer 23 的末端提示 token 激活替换到 Format-control 条件后，是否改变四选一行为。每个题目使用 ABCD、BCDA、CDAB、DABC 四种标签循环排列，并对排列结果取平均；另设等范数随机方向。模型均为本地 BF16、未量化、未训练、未修改权重。',
    '',
    '## 2. 结果',
    '',
    '| 模型 | Baseline | Full 源 | Wrong 源 | Random | Full−base | Wrong−base | Random−base |',
    '|---|---:|---:|---:|---:|---:|---:|---:|',
]
for model, result in all_results.items():
    count = result['counts']
    effect = result['effects']
    n = result['n_tasks']
    markdown.append(
        f"| {model} | {count['baseline']}/{n} | {count['full_source']}/{n} | "
        f"{count['wrong_source']}/{n} | {count['random_equal_norm']}/{n} | "
        f"{effect['full_source']['pp']:+.1f} pp | {effect['wrong_source']['pp']:+.1f} pp | "
        f"{effect['random_equal_norm']['pp']:+.1f} pp |"
    )

markdown += ['', '逐题配对 Bootstrap 95% 区间：', '']
for model, result in all_results.items():
    markdown.append(f"### {model}")
    for name, label in [
        ('full_source', 'Full 源'),
        ('wrong_source', 'Wrong 源'),
        ('random_equal_norm', '等范数随机'),
    ]:
        effect = result['effects'][name]
        markdown.append(
            f"- {label}：{effect['pp']:+.1f} pp；改善 {effect['improved']} 题，"
            f"受损 {effect['hurt']} 题；95% CI [{effect['ci'][0]:+.1f}, {effect['ci'][1]:+.1f}] pp"
        )
    markdown.append('')

markdown += [
    '## 3. 解释',
    '',
    '- Qwen3.5 的 Full 和 Wrong 源替换都产生正向因果变化，Wrong 源略强于 Full 源；等范数随机方向没有同方向收益。这说明 layer 23 的参考文本条件状态能够改变行为，但当前结果不能把该状态称为 systematic-debugging 的专属机制。',
    '- Qwen3 与 Qwen2.5 没有复现 Qwen3.5 的正向 Full/Wrong 替换效应：Qwen3 为 −2.1/−4.2 pp，Qwen2.5 为 +1.0/−7.3 pp。Qwen2.5 的随机方向为 0 pp，说明三模型之间存在明显模型依赖性。',
    '- 三模型结果支持“可干预的参考状态效应具有模型依赖性”，不支持“同一 Skill 在三模型中形成共享、稳定、Skill 特异的 layer 23 因果方向”。',
    '',
    '## 4. 方法核验与限制',
    '',
    '- Qwen2.5 guard：返回码 0；未超时；未被 guard 终止；峰值显存 6783/8151 MiB（83.2%）。',
    '- Qwen3.5 和 Qwen3 的输入、层数、四排列协议与 Qwen2.5 相同；三组原始输出分别为 `outputs/round136_qwen35_patch96`、`outputs/round138_qwen3_patch96`、`outputs/round140_qwen25_patch96`。',
    '- 干预发生在 Format-control 的同题提示末端，并从同题 Full/Wrong 条件取源激活，因此这是“同任务条件状态替换”，不是跨任务迁移，也不是对 Skill 特异差分 `Full−Wrong` 的纯净干预。',
    '- 95% 区间是任务级配对 bootstrap，题目来自受控研究探针，不能替代外部基准上的泛化检验。',
    '',
    '## 5. 下一步',
    '',
    '下一轮不直接修改权重。先做跨任务源激活转移：把源任务的 Full/Wrong layer 23 状态替换到另一个目标任务，设置同任务、同簇跨任务、异簇跨任务和等范数随机对照。若只有同任务有效，当前结果主要是任务状态注入；若同一 Skill 能在未见任务上选择性改变相关行为，才有资格继续分解 `Full−Wrong` 的特异机制，并进入阶段 2/3 或多层定位。',
    '',
]

(ROOT / 'ROUND141_THREE_MODEL_LAYER23_ACTIVATION_COMPARISON_2026-11-08.md').write_text(
    '\n'.join(markdown), encoding='utf-8'
)
(OUT / 'round141_three_model_layer23_summary.json').write_text(
    json.dumps(all_results, ensure_ascii=False, indent=2), encoding='utf-8'
)
print(json.dumps(all_results, ensure_ascii=False, indent=2))
