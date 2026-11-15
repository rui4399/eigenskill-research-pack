# 第三十二轮：相对深度 activation patch 扫描

## 目的

第三十一轮使用绝对层 14/21 比较三个模型。由于模型深度不同，本轮改用相对深度：

- 28 层模型：第 7、14、21 层，对应约 25%、50%、75%
- 24 层模型：第 6、12、18 层，对应约 25%、50%、75%

目标是检验 source patch 是否在不同模型的相同相对深度出现一致的类别选择性。

## 设置

- 任务：同一 216 题池，96 个基础题族
- 模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B
- 源：`non-unknown-only`
- 目标：format-control
- 位置：问题末尾 token
- 每个模型：216 × 3 层 × 3 条件 = 1944 条记录
- 三模型总计：5832 条记录
- BF16、无量化、无训练、无权重修改

## Qwen3-0.6B

| 相对深度 | source 翻转题族 | uncertainty source | operations source |
|---|---|---:|---:|
| 25% / 层 7 | `project_tracker_v18_12` | 24/60 | 30/60 |
| 50% / 层 14 | `diagnostic_v23_uncertainty_12` | 26/60 | 30/60 |
| 75% / 层 21 | `diagnostic_v23_uncertainty_12` | 26/60 | 30/60 |

第 7 层 source 改变了旧 V18 题族的 4 个位置变体，但随机对照也改变了两个题族中的部分记录。第 14、21 层仍复现 V23 的单个 uncertainty 题族。

## Qwen2.5-1.5B

| 相对深度 | source 翻转题族 | uncertainty source | operations source |
|---|---|---:|---:|
| 25% / 层 7 | `project_tracker_v17_04` | 25/60 | 29/60 |
| 50% / 层 14 | `project_tracker_v17_04`、`diagnostic_v23_uncertainty_12` | 27/60 | 29/60 |
| 75% / 层 21 | `project_tracker_v17_04` | 25/60 | 29/60 |

Qwen2.5-1.5B 在第 14 层 source 翻转两个题族，但 `project_tracker_v17_04` 在随机对照中也出现翻转。它没有显示出可跨深度、跨题族的唯一 source-specific 峰值。

## Qwen3.5-0.8B

| 相对深度 | source 翻转题族 | uncertainty source | operations source |
|---|---|---:|---:|
| 25% / 层 6 | 无 | 17/60 | 27/60 |
| 50% / 层 12 | 无 | 17/60 | 27/60 |
| 75% / 层 18 | 无 | 17/60 | 27/60 |

Qwen3.5-0.8B 在三个相对深度都没有 source 或 random 的离散预测翻转。

## Margin 改变量

| 模型 | 25% | 50% | 75% |
|---|---:|---:|---:|
| Qwen3-0.6B | +0.0008 | -0.0046 | +0.0023 |
| Qwen2.5-1.5B | -0.0057 | +0.0069 | -0.0001 |
| Qwen3.5-0.8B | -0.0005 | +0.0058 | +0.0007 |

三种模型在相同相对深度没有一致的 margin 方向：

- 25% 深度：Qwen3-0.6B 略正，Qwen2.5-1.5B 略负，Qwen3.5-0.8B 接近零。
- 50% 深度：Qwen3-0.6B 略负，另外两个模型略正。
- 75% 深度：三个模型都接近零，但只有 Qwen3-0.6B 仍在同一 V23 题族出现翻转。

## 解释

相对深度扫描没有发现跨模型一致的最佳层位，也没有发现一个深度在 uncertainty 上稳定优于 operations 的 source-specific 效应。

目前的结果支持：

1. Skill 上下文会改变模型的局部选项评分。
2. 效应的层位、题族和方向依赖模型。
3. Qwen3.5-0.8B 在当前实验中表现出较低的离散敏感性。
4. Qwen3-0.6B 与 Qwen2.5-1.5B 的少数翻转集中在不同题族，且部分被 random 对照复现。

目前不支持：

1. 存在跨模型共享的 Skill 特异方向。
2. 存在稳定的相对深度机制层。
3. 可以从一个模型提取方向并迁移到另一个模型。
4. 可以据此直接修改权重。

因此，activation patching 阶段已经形成一个较完整的可解释性负结果：隐藏状态差异和局部干预效应存在，但不能稳定归因于固定 Skill 方向，也不能跨任务和模型迁移。

## 下一步

第三十三轮不再继续盲目增加 patch 层位，而是完成模型 × Skill × Task 的行为交互模型：

1. 汇总三模型的 baseline、correct Skill、wrong Skill、format-control 行为结果。
2. 对每个模型–Skill–任务类别计算去除模型主效应和 Skill 主效应后的交互残差。
3. 用任务簇 bootstrap 和留出题族验证交互是否稳定。
4. 把 activation patch 的局部结果作为机制解释边界，与行为交互结果对齐。
5. 若行为交互也无法在留出题族复现，则论文主结论应转为：Skill 效果是条件化、任务依赖和模型依赖的，固定方向编辑不可行。

## 原始文件

- [干预脚本](../../activation_patch_probe.py)
- [Qwen3-0.6B 深度结果](./outputs/round32_qwen3_depth.jsonl)
- [Qwen2.5-1.5B 深度结果](./outputs/round32_qwen25_depth.jsonl)
- [Qwen3.5-0.8B 深度结果](./outputs/round32_qwen35_depth.jsonl)
- [Qwen3-0.6B guard](./outputs/round32_qwen3_depth_guard.json)
- [Qwen2.5-1.5B guard](./outputs/round32_qwen25_depth_guard.json)
- [Qwen3.5-0.8B guard](./outputs/round32_qwen35_depth_guard.json)
