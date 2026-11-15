# 第76轮：三模型难 Relevant 任务行为复现

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R71 新构造的 12 个较难 Relevant 任务，四个选项排列，共 48 个排列任务/模型  
条件：`format-control`、`rules-only`、`length-control`、`structure-control`、`full`、`wrong`

## 1. 实验目的

R73 显示 Qwen3.5-0.8B 在中等难度 Relevant 任务上没有出现 rules-only 增益。第76轮将同一批任务迁移到另外两个模型，检验这个结果是否是模型特异的，并保留长文本与结构控制以排除上下文干扰。

## 2. 总体结果

| 模型 | format | rules-only | rules−format | length | structure | full | wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 66.7% | 62.5% | −4.2 pp | 25.0% | 29.2% | 27.1% | 29.2% |
| Qwen2.5-1.5B | 83.3% | 91.7% | **+8.4 pp** | 33.3% | 33.3% | 29.2% | 35.4% |
| Qwen3.5-0.8B | 79.2% | 77.1% | −2.1 pp | 35.4% | 39.6% | 31.2% | 31.2% |

长文本条件在三个模型上都显著低于格式控制。rules-only 则出现模型分歧：Qwen2.5-1.5B 提升，另外两个模型轻微下降。

## 3. 任务对 bootstrap

bootstrap 单位为 12 个原始任务对，重采样 20,000 次。下表是相对于 format-control 的百分点差值和 95% CI。

| 模型 | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | −4.2 [−12.5, +4.2] | −41.7 [−68.8, −10.4] | −37.5 [−66.7, −4.2] | −39.6 [−66.7, −10.4] | −37.5 [−64.6, −8.3] |
| Qwen2.5-1.5B | **+8.3 [0.0, +20.8]** | −50.0 [−79.2, −14.6] | −50.0 [−75.0, −18.8] | −54.2 [−81.2, −22.9] | −47.9 [−77.1, −14.6] |
| Qwen3.5-0.8B | −2.1 [−12.5, +6.2] | −43.8 [−66.7, −16.7] | −39.6 [−66.7, −8.3] | −47.9 [−68.8, −22.9] | −47.9 [−66.7, −25.0] |

Qwen2.5 的 rules-only 区间下界落在 0，但区间边界来自离散的 12 对任务，仍需要更多独立任务确认。

## 4. 主要发现

### 4.1 长文档干扰跨模型稳定

`length-control`、`structure-control`、`full`、`wrong` 在三个模型上都造成大幅退化。这个结果与第63–64轮一致，说明长参考上下文和结构变化是稳定的主效应。

### 4.2 短规则摘要出现模型 × 规则交互候选

同一短规则摘要在三模型上的相对格式差异为：

\[
(-4.2,\;+8.4,\;-2.1)\text{ pp}
\]

这比此前长文档条件更接近 EigenSkill 要研究的对象，因为它排除了大部分长度和文档结构干扰。当前可以把 Qwen2.5-1.5B × systematic-debugging 标记为候选正向适配，把另外两个模型标记为中性或轻微负向。

但这还不是稳定交互证据，原因包括：

1. 只有 12 个原始任务对；
2. 任务是围绕 debugging 规则构造的受控探针；
3. 同一批任务可能与 Qwen2.5 的训练分布更匹配；
4. 还没有独立任务复现；
5. 还没有 hidden-state 的跨模型行为预测证据。

### 4.3 需要区分规则语义效应与模型基线差异

Qwen2.5 的 format 基线为 83.3%，Qwen3 为 66.7%，Qwen3.5 为 79.2%。因此 +8.4 pp 可能部分依赖于模型在这批任务上的初始错误构成。下一轮必须报告逐题修复矩阵，而不是只报告净准确率差值。

## 5. 对可解释性路线的影响

现在可以进入一个更严格的因果候选筛选阶段，但还不能直接做权重修改。优先级如下：

1. 对 Qwen2.5 × rules-only 的 12 个任务做完全独立的第二批难 Relevant 任务；
2. 同时保留 Qwen3 和 Qwen3.5 作为负向/中性模型对照；
3. 对复现任务采集短规则 hidden state；
4. 预测逐题修复矩阵，并校正排列位置；
5. 只有行为交互在独立任务上复现，才做多 token activation patching。

## 6. 当前阶段判断

EigenSkill 目前最有希望的研究对象不再是“完整 Skill 文档对应什么固定向量”，而是：

\[
\text{短规则摘要}
\times
\text{模型}
\times
\text{任务难度}
\rightarrow
\text{逐题行为变化}
\]

这一轮首次在三个真实预训练模型之间看到短规则摘要的方向分歧，但它仍然只是候选现象。要进入论文的核心结果，至少需要独立任务复现和内部表征预测。

## 7. 可复核文件

- 任务：[round71_hard_relevant_four_positions.json](outputs/round71_hard_relevant_four_positions.json)
- Qwen3：[round74_qwen3_hard_behavior.jsonl](outputs/round74_qwen3_hard_behavior.jsonl)
- Qwen2.5：[round75_qwen25_hard_behavior.jsonl](outputs/round75_qwen25_hard_behavior.jsonl)
- Qwen3.5：[round71_qwen35_hard_behavior.jsonl](outputs/round71_qwen35_hard_behavior.jsonl)
- bootstrap：[round76_hard_relevant_bootstrap.json](outputs/round76_hard_relevant_bootstrap.json)
- 运行脚本：[run_round63_structure_control.py](../../run_round63_structure_control.py)
