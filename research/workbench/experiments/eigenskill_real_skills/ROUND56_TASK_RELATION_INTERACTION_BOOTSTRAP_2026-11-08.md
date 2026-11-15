# 第56轮：模型 × 任务关系交互的任务簇 Bootstrap

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
数据：R40 四位置关系复验与 R41 独立 holdout  
精度：BF16；无量化、无训练、无权重修改

## 1. 分析对象

对每个模型、任务关系和原始题对，先计算四个选项排列的准确率差：

\[
\delta_{m,r,p}=P(\mathrm{full})-P(\mathrm{format})
\]

然后在原始题对层面做 20,000 次 bootstrap。最后从模型 × 关系单元中去除模型主效应和关系主效应：

\[
I_{m,r}=\delta_{m,r}-\bar\delta_{m,\cdot}-\bar\delta_{\cdot,r}+\bar\delta_{\cdot,\cdot}
\]

这里的交互残差衡量行为层面上某个模型对某种任务关系的额外响应，不等于内部神经机制。

## 2. R40：30 个原始题对/关系

| 模型 | Relevant delta | Irrelevant delta | Conflicting delta |
|---|---:|---:|---:|
| Qwen3-0.6B | +3.3 pp | +5.8 pp | +7.5 pp |
| Qwen2.5-1.5B | −9.2 pp | −18.3 pp | −5.8 pp |
| Qwen3.5-0.8B | −9.2 pp | −1.7 pp | −3.3 pp |

R40 的交互残差区间整体较宽，未得到稳定的模型 × 关系特异单元。Qwen2.5-1.5B 的 Irrelevant 单元残差约 −5.9 pp，bootstrap 区间约 [−12.0, 0.0]，接近边界；其他单元区间均跨越 0。

## 3. R41：16 个独立原始题对/关系

| 模型 | 关系 | delta | 交互残差 | 95% bootstrap CI |
|---|---|---:|---:|---:|
| Qwen3-0.6B | Relevant | +3.1 pp | +4.0 pp | [−2.4, +11.1] pp |
| Qwen3-0.6B | Irrelevant | +1.6 pp | −3.8 pp | [−9.2, +1.4] pp |
| Qwen3-0.6B | Conflicting | +1.6 pp | −0.2 pp | [−5.7, +5.4] pp |
| Qwen2.5-1.5B | Relevant | −4.7 pp | +6.1 pp | [−0.3, +12.3] pp |
| Qwen2.5-1.5B | Irrelevant | −7.8 pp | −3.3 pp | [−9.0, +2.3] pp |
| Qwen2.5-1.5B | Conflicting | −10.9 pp | −2.8 pp | [−8.9, +3.1] pp |
| Qwen3.5-0.8B | Relevant | −28.1 pp | −10.1 pp | [−20.1, −0.7] pp |
| Qwen3.5-0.8B | Irrelevant | −4.7 pp | +7.1 pp | [+0.2, +14.2] pp |
| Qwen3.5-0.8B | Conflicting | −12.5 pp | +3.0 pp | [−5.9, +11.5] pp |

## 4. 主要发现

R41 的独立数据中，Qwen3.5-0.8B 同时表现出：

- Relevant 交互残差显著为负；
- Irrelevant 交互残差显著为正；
- Conflicting 单元区间跨 0。

这说明 Qwen3.5-0.8B 对完整 `systematic-debugging` 文本的响应不能只用模型总体受损或 Skill 文本总体有害解释。它在不同任务关系上的变化方向不同，行为层面存在值得研究的模型 × 关系交互。

但该结果仍有三个边界：

1. 每个关系只有 16 个原始题对；
2. 任务由研究者按照 Skill 规则构造，尚不是外部基准；
3. 交互残差来自正确率，尚未定位导致变化的内部计算。

## 5. 与过程干预结果的关系

前面的 R42–R55 已经显示隐藏状态差异和少量过程 span 敏感性，但目标 span 没有在独立任务上稳定超过随机 span。R56 因此提供了更可靠的行为选择标准：如果继续做机制分析，应优先研究 Qwen3.5-0.8B 在 R41 Relevant 与 Irrelevant 之间的差异，而不是把 Qwen3-0.6B R52 的两个修复当作机制候选。

机制问题应改写为：

> 哪些内部状态特征能够预测 Qwen3.5-0.8B 在 Relevant 任务中受到完整 Skill 干扰、但在 Irrelevant 任务中不受到同样干扰？

## 6. 下一步

下一轮用 R48 的 24 个新任务作为行为复验池，三模型统一运行 `format-control/full/wrong`，并按 Relevant、Irrelevant、Conflicting 分层。目标是验证 R41 的 Qwen3.5-0.8B 交互是否能在新的任务族上保留。若保留，再进行跨任务隐藏状态预测；若消失，应把 R41 交互降级为受控题库特有现象。

## 7. 可复核文件

- R40 分析：[round56_relation_interaction_bootstrap.json](outputs/round56_relation_interaction_bootstrap.json)
- R41 分析：[round56_holdout_relation_interaction_bootstrap.json](outputs/round56_holdout_relation_interaction_bootstrap.json)
- 分析脚本：[analyze_model_relation_interaction.py](../analyze_model_relation_interaction.py)
- R41 原始报告：[ROUND41_INDEPENDENT_HOLDOUT_2026-11-08.md](ROUND41_INDEPENDENT_HOLDOUT_2026-11-08.md)
