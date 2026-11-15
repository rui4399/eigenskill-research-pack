import json
import numpy as np
from pathlib import Path

ROOT = Path('/mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills')
OUT = ROOT / 'outputs'

rows = [json.loads(line) for line in (OUT / 'round143_qwen35_cross_task24').read_text(encoding='utf-8').splitlines()]
groups = {}
for row in rows:
    groups.setdefault((row['target_id'], row['intervention']), []).append(row)
conditions = ['baseline', 'full_same_task', 'full_cross_task', 'wrong_cross_task', 'random_equal_norm']
accuracy = {}
for condition in conditions:
    accuracy[condition] = {}
    for (task_id, name), values in groups.items():
        if name != condition:
            continue
        keys = values[0]['scores'].keys()
        average = {key: sum(value['scores'][key] for value in values) / len(values) for key in keys}
        prediction = max(average, key=average.get)
        accuracy[condition][task_id] = prediction == values[0]['gold']
task_ids = sorted(accuracy['baseline'])
effects = {}
for condition in conditions[1:]:
    delta = np.array([
        int(accuracy[condition][task]) - int(accuracy['baseline'][task])
        for task in task_ids
    ], dtype=float)
    rng = np.random.default_rng(7)
    bootstrap = np.array([
        delta[rng.integers(0, len(delta), len(delta))].mean()
        for _ in range(20000)
    ])
    effects[condition] = {
        'pp': float(delta.mean() * 100),
        'improved': int((delta > 0).sum()),
        'hurt': int((delta < 0).sum()),
        'ci': [float(value * 100) for value in np.quantile(bootstrap, [0.025, 0.975])],
    }

round144 = [
    '# 第 19 轮：跨任务激活替换 pilot（2026-11-08）', '',
    '## 实验设计', '',
    '使用 Qwen3.5-0.8B、BF16、未量化、layer 23，在 24 个目标题上比较 Format-control baseline、同任务 Full 激活、相邻另一题的 Full 激活、相邻另一题的 Wrong 激活和等范数随机方向。每题采用 ABCD、BCDA、CDAB、DABC 四种排列，按题目平均 log-prob 做最终预测。', '',
    '## 结果', '',
    '| 条件 | 正确数 | 相对 baseline | 改善题数 | 受损题数 | 95% CI |',
    '|---|---:|---:|---:|---:|---:|',
]
for condition in conditions:
    count = sum(accuracy[condition].values())
    if condition == 'baseline':
        round144.append(f'| {condition} | {count}/24 | — | — | — | — |')
    else:
        effect = effects[condition]
        round144.append(f"| {condition} | {count}/24 | {effect['pp']:+.1f} pp | {effect['improved']} | {effect['hurt']} | [{effect['ci'][0]:+.1f}, {effect['ci'][1]:+.1f}] pp |")
round144 += [
    '', '## 结论', '',
    '- 同任务 Full 替换仅出现 +4.2 pp，24 题区间很宽，不能单独视为稳定收益。',
    '- 相邻题的 Full 或 Wrong 激活都把正确数降到 2/24，均为 −79.2 pp；等范数随机方向保持 21/24。跨任务注入不是可迁移的 Skill 方向，而是把源任务状态强行放入目标任务，造成严重任务错配。',
    '- 该结果支持“当前 layer 23 末端状态含有任务特异信息”，同时否定把单题的 `h_full-h_format` 直接当作跨任务 Skill 向量。它没有证明某个单一 Skill 电路已经被找到。',
    '', '## Guard 与原始文件', '',
    '- Qwen3.5：返回码 0，未超时、未被 guard 终止，峰值显存 6018/8151 MiB（73.8%）。',
    '- 原始输出：`outputs/round143_qwen35_cross_task24`；guard：`outputs/round143_qwen35_cross_task24_guard.json`。',
    '', '## 下一步', '',
    '先停止直接跨任务复制单个激活。下一步应改为跨任务平均的 Skill 条件差分，并用 held-out 任务验证；同时在 layer 6/11/17/23 比较任务状态与 Skill 差分的可分离程度。只有平均差分在未见任务保持选择性，才继续做 `Full−Wrong` 对比或阶段 2/3 干预。', ''
]
(ROOT / 'ROUND144_CROSS_TASK_ACTIVATION_PILOT_2026-11-08.md').write_text('\n'.join(round144), encoding='utf-8')

master = [
    '# EigenSkill 本地真实预训练模型实验总报告',
    '',
    '> 汇总范围：本地 BF16、未量化真实预训练模型与真实 Skills 的实验链。报告截至 2026-11-08 第 19 轮。所有结果均来自本地模型推理；没有把合成模型结果写成预训练模型结果。',
    '',
    '## 0. 最终结论先说',
    '',
    '目前最稳固的结论是：真实 Skill 文本能够改变不同模型在受控任务上的行为和隐藏状态，但这些变化不能简化为一个跨任务、跨模型、固定的 Skill 向量；直接等范数权重编辑没有形成可靠的目标能力增强；当前最强的因果证据是某些模型的任务条件状态可以改变行为，而跨任务复制该状态会严重失败。EigenSkill 现在更适合表述为“模型 × Skill × 任务的条件化内部计算”，而不是“每个 Skill 对应一个可直接写入权重的方向”。',
    '',
    '## 1. 研究问题的演化',
    '',
    '| 阶段 | 问题 | 当前判断 |',
    '|---|---|---|',
    '| 早期 | Skill 文本是否留下稳定隐藏特征？ | 有稳定差异，但不等于能力机制 |',
    '| 过程实验 | Skill 是否对应执行步骤的表征？ | 有阶段差异，但正确与错误 Skill 的变化方向高度相似 |',
    '| 共享/特异 | 是否存在共享机制和 Skill 特异机制？ | 共享方向有迹象，特异性尚未因果证明 |',
    '| 多模型矩阵 | 模型 × Skill 是否有交互？ | 有候选交互，需去除主效应并用未见任务复现 |',
    '| 权重编辑 | 固定方向能否增强目标 Skill？ | 当前等范数编辑不支持，直接编辑暂停 |',
    '| 因果解释 | 哪些内部状态真正改变行为？ | Qwen3.5 layer 23 有任务条件因果效应；跨模型不共享 |',
    '| 迁移 | 状态是否能跨任务复用？ | 本轮 pilot 强烈否定单题状态的直接迁移 |',
    '',
    '## 2. 实验链按轮次总结',
    '',
    '### R1–R8：真实模型与真实 Skill 的基础行为和表征',
    '',
    '- 使用 Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B 等本地真实预训练模型，BF16、未量化。',
    '- 比较 None、正确 Skill、错误 Skill、Format-control 等条件，确认 Skill 文本会改变输出行为和隐藏状态。',
    '- 隐藏状态差异在重复任务上较稳定，但仅凭余弦相似度无法证明是 Skill 功能方向；上下文长度、结构化输出和格式要求都是混淆因素。',
    '',
    '### R9–R11：等范数权重编辑',
    '',
    '- 将 Primary、Placebo、Random 等方向的权重扰动统一到约 4% 相对 Frobenius 范数。',
    '- Primary remove 对目标条件有约 −5.5 pp 变化，但 Placebo/Random 对照显示方向特异性不足；Primary add 反而改善无 Skill 条件。',
    '- 结论：固定平均特征方向不能被当成目标 Skill 的功能权重方向；还必须区分权重范数与真实输入上的模块输出扰动。直接权重编辑暂停。',
    '',
    '### R12：多步骤过程隐藏状态',
    '',
    '- Qwen3-0.6B、systematic-debugging 与 verification-before-completion，分观察证据、选择动作、判断完成条件三个阶段。',
    '- 正确 Skill 与错误 Skill 相对无 Skill 的变化方向余弦约为 0.963、0.939、0.937。两种 Skill 的共同变化很强，说明“结构化工作过程响应”可能比固定 Skill 方向更基础。',
    '- 但正确与错误 Skill 方向相近，也说明结果可能来自通用格式、较长上下文或分阶段回答。',
    '',
    '### R13–R15：共享/特异分离与规模扩大',
    '',
    '- 加入 format-control，把两个真实 Skill 的差分相对格式基线拆为共享方向和特异方向。',
    '- 扩大 Skills、任务与模型横向对比，形成模型 × Skill 配对矩阵。',
    '- 发现同一 Skill 在不同模型上可能正负方向不同，但当时每个单元任务数较少，且 SHA256 映射、相关性标注和任务独立性是主要缺口。',
    '',
    '### R16–R17：未见任务复现',
    '',
    '- `project-tracker` 在三个模型上出现初步正向信号；`caveman`、`shadcn` 的收益依模型和任务分布变化。',
    '- 正确 Skill 相对 Format-control 的增益 G 与正确相对错误 Skill 的差异 R 必须同时报告，因为错误 Skill 本身可能造成干扰。',
    '- 当前证据支持受控任务中的候选交互，不足以证明广泛泛化或神经电路。',
    '',
    '### R18：循环标签校准、隐藏状态与同任务因果替换',
    '',
    '- 修复了选项标签位置偏差：早期 Qwen3/Qwen3.5 结果全部预测 A，已排除；采用 ABCD、BCDA、CDAB、DABC 循环排列。',
    '- 96 题行为结果：Qwen3.5 Full−Format +15.6 pp，Qwen3 −4.2 pp，Qwen2.5 0 pp；Wrong−Format 分别 +18.8、−9.4、−8.3 pp。',
    '- 隐藏状态与逐题行为的关联具有模型差异：Qwen3.5 layer 23 Wrong delta norm 相关约 +0.427，Qwen3 约 −0.160，Qwen2.5 约 −0.102；没有跨模型共享预测方向。',
    '- 同任务 layer 23 激活替换：Qwen3.5 Full +14.6 pp、Wrong +17.7 pp、随机 −3.1 pp；Qwen3 Full −2.1 pp、Wrong −4.2 pp、随机 +1.0 pp；Qwen2.5 Full +1.0 pp、Wrong −7.3 pp、随机 0 pp。',
    '- 因此 Qwen3.5 的确有可干预的参考状态效应，但 Wrong 强于 Full，不能称为 systematic-debugging 专属机制；Qwen3 和 Qwen2.5 没有复现同一正向因果效应。',
    '',
    '### R19：跨任务激活替换 pilot',
    '',
    '- Qwen3.5、24 个目标题；同任务 Full 22/24，baseline 21/24；相邻另一题 Full 与 Wrong 都只有 2/24；随机 21/24。',
    '- 跨任务 Full/Wrong 相对 baseline 均为 −79.2 pp，随机方向为 0 pp。',
    '- 这不是 Skill 方向可迁移的证据，恰恰说明单题 layer 23 末端状态强烈编码了任务内容。下一步必须用跨任务平均差分和留出任务，而不是复制单个源激活。',
    '',
    '## 3. 现在能写进论文的主张',
    '',
    '### 可以主张',
    '',
    '1. 真实 Skills 会在真实预训练模型上改变受控任务行为和内部状态。',
    '2. Skill 效果依赖模型和任务；同一 Skill 不能脱离模型 × 任务条件讨论。',
    '3. 固定平均隐藏方向和等范数权重编辑没有显示可靠的目标 Skill 增强。',
    '4. 至少在 Qwen3.5 layer 23，条件状态替换可引起行为变化，且随机等范数对照不复现；这种效应在 Qwen3 和 Qwen2.5 没有相同地复现。',
    '5. 单题条件状态不能直接跨任务迁移，说明可解释对象更可能是任务条件化计算过程。',
    '',
    '### 暂时不能主张',
    '',
    '1. 不能说每个 Skill 对应一个固定向量或固定神经电路。',
    '2. 不能说已经找到共享 Skill 子空间或 Skill 特异因果子空间。',
    '3. 不能说 Qwen3.5 的正向替换效应是 systematic-debugging 专属，因为 Wrong 源更强。',
    '4. 不能说低秩模型已经被证明；模型数量少时低秩可能是矩阵维度造成的数学约束。',
    '5. 不能说权重编辑已经能可靠增强 Skill，也不能把受控研究探针结果当作外部基准泛化。',
    '',
    '## 4. 当前最合理的理论对象',
    '',
    '将研究对象从固定方向 `u_s` 改为条件化计算：',
    '',
    '`H(m, s, x, l, t)`',
    '',
    '其中 m 是模型，s 是 Skill，x 是任务，l 是层，t 是执行阶段。需要分解的不是单独的 Skill 差分，而是：',
    '',
    '`H(m, s, x, l, t) − H(m, format, x, l, t)`',
    '',
    '并进一步用多个任务平均、留出任务预测和跨模型复现来估计共享成分与特异成分。',
    '',
    '## 5. 可复现实验文件',
    '',
    '- 三模型 layer 23 因果汇总：`ROUND141_THREE_MODEL_LAYER23_ACTIVATION_COMPARISON_2026-11-08.md`',
    '- 跨任务 pilot：`ROUND144_CROSS_TASK_ACTIVATION_PILOT_2026-11-08.md`',
    '- 三模型因果摘要数据：`outputs/round141_three_model_layer23_summary.json`',
    '- Qwen3.5 跨任务原始数据：`outputs/round143_qwen35_cross_task24`',
    '- Qwen2.5 guard：`outputs/round140_qwen25_patch96_guard.json`',
    '- GPU guard 工具：`sources/run_with_gpu_guard.py`',
    '',
    '## 6. 后续实验顺序',
    '',
    '1. 对多个源任务取平均的 Full−Format、Wrong−Format 差分，避免单题状态污染。',
    '2. 在未见任务上做 held-out 预测，比较 hidden feature、输入长度、log-prob 和任务簇基线。',
    '3. 同时扫描 layer 6/11/17/23，报告任务状态、Skill 差分和随机方向的输出扰动。',
    '4. 若平均差分可迁移，再做 Full−Wrong 特异干预和阶段 2/3 过程干预。',
    '5. 只有出现跨任务、跨模型可复现的特异因果效应，才重新考虑低秩表示或小幅权重编辑。',
    '',
]
(ROOT / 'EIGENSKILL_ALL_ROUNDS_MASTER_SUMMARY_2026-11-08.md').write_text('\n'.join(master), encoding='utf-8')
(OUT / 'round144_cross_task_summary.json').write_text(json.dumps({'n_tasks': len(task_ids), 'counts': {c: sum(accuracy[c].values()) for c in conditions}, 'effects': effects}, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'counts': {c: sum(accuracy[c].values()) for c in conditions}, 'effects': effects}, ensure_ascii=False, indent=2))
