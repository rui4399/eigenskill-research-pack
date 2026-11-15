# 第49轮：未见任务上的连续 span 软决策分析

日期：2026-11-08  
数据：R48 全新任务集的 384 条连续 span 干预记录  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改

## 1. 为什么分析 margin

R48 中目标连续 span 没有改变任何最终选项预测。为了排除“改变了软决策但没有跨过答案阈值”的可能，第49轮分析每道题的选项 margin 变化：

\[
\Delta m = m_{\mathrm{intervention}}-m_{\mathrm{baseline}}
\]

同时比较 format source span 和等范数随机 span。

## 2. 总体结果

| 干预 | 平均 margin 变化 | 平均绝对变化 | 最大绝对变化 | 正向 / 负向 |
|---|---:|---:|---:|---:|
| format source span | -0.0014 | 0.0138 | 0.0351 | 44 / 52 |
| full source span | +0.0136 | 0.0593 | 0.2064 | 64 / 32 |
| random equal norm span | +0.0080 | 0.0377 | 0.1641 | 50 / 46 |

目标 span 的软决策扰动比 format source 和随机 span 更大，但平均变化很小，且 R48 中没有跨过任何一道题的最终答案阈值。

## 3. 按任务关系分组

| 关系 | full 平均变化 | full 平均绝对变化 | random 平均变化 |
|---|---:|---:|---:|
| Relevant | -0.0201 | 0.0716 | +0.0007 |
| Irrelevant | +0.0290 | 0.0450 | +0.0233 |
| Conflicting | +0.0319 | 0.0613 | +0.0001 |

目标连续 span 对 Relevant 任务的平均 margin 是负向的，对 Irrelevant 和 Conflicting 是正向的。这个方向与“完整 Skill 应该增强 Relevant 任务”的解释不一致。

## 4. 当前解释

R49 说明连续 span 干预确实可以改变模型的软决策状态，但该改变：

- 没有在未见任务上改变离散答案；
- 没有在 Relevant 上表现出一致的正向方向；
- 在 Irrelevant 和 Conflicting 上同样存在；
- 与随机 span 相比有更大扰动，但还没有 Skill-specific 的行为结果。

因此，这一结果更支持“上下文源状态能扰动局部决策边界”，不支持“它编码了可泛化的 Skill 功能方向”。

## 5. 对论文的作用

这轮补上了一个重要的负结果控制：即使不看最终准确率，目标 span 也没有在未见 Relevant 任务上形成一致的软决策增益。论文中可以把 R46–R49 作为连续激活干预的探索性结果与任务级失败复现，明确区分：

1. 隐藏状态差异存在；
2. 连续替换能够产生局部软扰动；
3. 该扰动没有形成跨任务、关系特异的可解释因果方向。

## 6. 下一步

下一轮进入真正的过程级干预：使用 R45 的三个阶段上下文，对“下一步动作”阶段的连续生成 token 做 source-versus-format 和 random 对照。若过程级干预仍不具备任务级泛化，机制路线可以正式收束，把主要论文结果集中到模型 × Skill × 任务交互的行为预测和负结果边界。

## 7. 可复核文件

- 分析结果：[round49_soft_margin_analysis.json](outputs/round49_soft_margin_analysis.json)
- 原始数据：[round48_multitoken.jsonl](outputs/round48_multitoken.jsonl)
- 任务集：[round48_independent_holdout_four_positions.json](outputs/round48_independent_holdout_four_positions.json)
