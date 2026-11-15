# 第48轮：未见任务上的连续 span 干预复现

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
干预：第11层、问题末尾连续 8 token、完整 Skill 源状态

## 1. 目的

R46–R47 在旧任务上观察到一个候选现象：完整 Skill 源状态的连续 span 替换能够修复某些任务的四个位置变体。第48轮使用完全新建的任务集进行任务级留出验证，检验这个效应能否迁移到未见任务。

## 2. 新任务集

- 24 个全新原始任务；
- Relevant、Irrelevant、Conflicting 各 8 个；
- 每个任务 4 个选项位置变体；
- 共 96 个任务记录；
- gold 选项 A/B/C/D 各 24 个；
- 任务没有出现在 R41–R47 的任务文件中。

推理条件为 `baseline_format`、`format_source_span`、`full_source_span` 和 `random_equal_norm_span`，共 384 条记录。GPU guard 通过，显存峰值约 3143 MiB / 8151 MiB。

## 3. 结果

| 关系 | baseline | full source span | random span | full 预测变化 |
|---|---:|---:|---:|---:|
| Relevant | 12.5% | 12.5% | 12.5% | 0/32 |
| Irrelevant | 62.5% | 62.5% | 62.5% | 0/32 |
| Conflicting | 50.0% | 50.0% | 50.0% | 0/32 |

三个关系类别中，目标连续 span 干预均没有改变任何一个最终选项预测；随机连续 span 也没有改变预测。目标方向的平均 margin 有小幅变化，但没有转化为离散行为变化。

## 4. 对 R46–R47 的修正解释

R46 和 R47 中的目标替换效应全部集中在旧任务中的两个原始任务：一个 Relevant 任务和一个 Irrelevant 任务，各自的四个位置变体同时被修复。R48 的未见任务没有复现这一效应，因此当前不能把它解释成可泛化的 Skill 特异方向。

目前最符合所有数据的解释是：连续 span 替换有时会移动某个任务的局部选项边界，但这种移动依赖任务内容、原始 margin 或词汇结构，不能迁移到新任务。R46–R47 可以作为“局部因果扰动候选”的探索性结果，不能作为 EigenSkill 功能机制的确认。

## 5. 论文主线的更新

截至 R48，可以比较严谨地写出：

1. 真实 Skills 在受控任务中会改变模型行为；
2. 效应依赖模型、任务和 Skill 关系类型；
3. Skill 条件会改变隐藏状态和多阶段生成轨迹；
4. 单点隐藏状态替换没有稳定行为效应；
5. 连续 span 替换偶尔能改变旧任务的局部决策边界；
6. 该连续 span 效应在未见任务上没有复现，因此尚未形成可泛化、Skill 特异的因果机制。

这使论文的可解释性结论应保持为“相关轨迹与局部因果扰动的边界分析”，不能声称已经找到了可编辑的 Skill 电路。

## 6. 下一步

下一轮不再继续扩大同一种单点或问题末尾 span 替换，而做两个补充：

- 使用选项 log-prob 和 margin，而不是只看离散正确率，检查未见任务上的连续 span 是否仍有一致的软决策效应；
- 在真正的多阶段生成过程上，对“下一步动作”阶段的连续回答 token 做过程级干预，区分静态问题 token 影响与执行阶段影响。

如果过程级干预也不能在任务级留出上复现，论文应把机制部分收束为负结果，并把主要贡献放在模型 × Skill × 任务关系的行为交互与可预测性上。

## 7. 可复核文件

- 任务：[round48_independent_holdout_four_positions.json](outputs/round48_independent_holdout_four_positions.json)
- 结果：[round48_multitoken.jsonl](outputs/round48_multitoken.jsonl)
- 分析：[round48_analysis.json](outputs/round48_analysis.json)
- GPU guard：[round48_multitoken_guard.json](outputs/round48_multitoken_guard.json)
- 任务生成脚本：[build_round48_tasks.py](../../build_round48_tasks.py)
- 干预脚本：[round46_multitoken_activation_patch.py](../../round46_multitoken_activation_patch.py)
