# 第47轮：连续 span 干预的关系类型扩展

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
干预：第11层、问题末尾连续 8 token、完整 Skill 源状态与等范数随机 span

## 1. 实验目的

第46轮的目标替换在一个 Relevant 原始任务的四个位置变体上全部修复。第47轮把协议扩展到第41轮的全部 48 个独立任务，分别包含 Relevant、Irrelevant、Conflicting 三种关系，以判断该效应是否关系特异。

规模为 48 个原始任务 × 4 个位置变体 × 4 个干预条件 = 768 条记录。GPU guard 通过，峰值显存约 3230 MiB / 8151 MiB。

## 2. 关系分组结果

| 关系 | baseline | full source span | random span | full 变化 |
|---|---:|---:|---:|---:|
| Relevant | 37.5% | 43.8% | 40.6% | +6.3 pp |
| Irrelevant | 56.3% | 62.5% | 60.9% | +6.3 pp |
| Conflicting | 12.5% | 12.5% | 14.1% | 0.0 pp |

目标方向的变化明细：

- Relevant：4 个预测变化，全部修复，集中于 `r41-relevant-04` 的四个位置变体；
- Irrelevant：4 个预测变化，全部修复，集中于 `r41-irrelevant-09` 的四个位置变体；
- Conflicting：0 个预测变化。

## 3. 当前判断

R46 的连续 span 信号在 R47 中没有表现为 Relevant 专属效应。它在 Irrelevant 上也修复了一个任务，在 Conflicting 上没有作用。更符合当前证据的解释是：

1. 连续隐藏替换确实能影响部分任务的选项边界；
2. 影响可能依赖任务的词汇、结构或原始 margin；
3. 当前的 `full` 源 span 仍混合了 Skill 内容、上下文长度和任务决策状态；
4. 还没有得到 Skill 特异的因果方向。

这一轮也说明，不能只报告总体准确率。+6.3 个百分点在 Relevant 和 Irrelevant 中都出现，而且每类都由一个任务的四个位置变体贡献；任务级留出是下一步的必要条件。

## 4. 下一步

下一轮不再只扩展同一批任务的关系标签，而是建立新的独立任务集，预先分成训练任务和留出任务：

- 用训练任务估计连续 span 方向；
- 在未见任务上只测试目标 span 与随机 span；
- 记录任务级变化、四位置一致性和输入 margin；
- 同时加入只改变 Skill 文本长度的 placebo。

如果未见任务不能复现，当前连续 span 结果应归类为任务边界扰动；如果能在 Relevant 任务复现而在 Irrelevant 不复现，才有资格进入更大模型和过程级干预。

## 5. 可复核文件

- 结果：`outputs/round47_allrelations_multitoken.jsonl`
- 分析：[round47_allrelations_analysis.json](outputs/round47_allrelations_analysis.json)
- GPU guard：`outputs/round47_allrelations_multitoken_guard.json`
- 脚本：[round46_multitoken_activation_patch.py](../../round46_multitoken_activation_patch.py)
