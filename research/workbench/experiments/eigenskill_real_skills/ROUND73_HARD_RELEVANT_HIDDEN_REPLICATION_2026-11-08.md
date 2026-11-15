# 第73轮：中等难度 Relevant 任务上的 hidden-state 复现

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：新构造的 12 个较难 Relevant 任务，四个选项排列，共 48 个排列任务  
条件：`format-control`、`rules-only`、`structure-control`、`length-control`、`full`、`wrong`

## 1. 为什么增加这批任务

第70轮中，R48 Relevant 任务的格式控制正确率为 96.9%，rules-only 也为 96.9%，没有逐题行为变化，因此 hidden-state 特征没有足够的标签可预测。

本轮重新构造了 12 个需要区分相似诊断假设、比较中间状态、验证边界条件的任务，并保留四个选项排列。目标是让格式控制落在中等难度区间，给规则摘要留下实际修复或退化的空间。

## 2. 行为结果

| 条件 | 正确率 |
|---|---:|
| format-control | 79.2% |
| rules-only | 77.1% |
| structure-control | 39.6% |
| length-control | 35.4% |
| full | 31.2% |
| wrong | 31.2% |

格式控制确实降到了可以分析的难度，但 rules-only 没有提升总体正确率，反而低 2.1 pp。它仍然远高于长文档和结构控制条件。

排列位置存在明显影响：format-control 在四个位置上的正确率为 83.3%、75.0%、75.0%、83.3%；full 为 66.7%、0%、25.0%、33.3%。因此后续统计必须保留位置变量，不能只比较总体均值。

## 3. Hidden-state 结果

在 48 个 Relevant 排列任务上采集了 144 组状态，覆盖 embedding 输出至第24层。GPU guard 通过，峰值显存约 2424 MiB / 8151 MiB。

第11层平均余弦：

| 比较 | 平均余弦 |
|---|---:|
| rules-only vs format-control | 0.970 |
| structure-control vs format-control | 0.922 |
| rules-only vs structure-control | 0.932 |

rules-only 与格式控制的状态相似度仍明显高于结构控制，说明短规则摘要没有像长结构文本一样把模型推到远离格式基线的状态。

## 4. 逐题行为变化预测

将每个排列任务的正确性差异定义为：

\[
\Delta y_i = y_i(\mathrm{rules\text{-}only})-y_i(\mathrm{format})
\]

第11层的探索性 Pearson 相关为：

| 特征 | 与 \(\Delta y_i\) 的相关 |
|---|---:|
| rules/format 余弦 | +0.137 |
| rules/format 状态差的 L2 范数 | −0.205 |
| structure/format 余弦与结构条件变化 | −0.151 |

这三个数都不足以支持可用的行为预测特征。尤其是 +0.137 的相关很弱，且尚未经过留出任务验证、位置校正或多层扫描校正。

## 5. 本轮结论

### 支持的结论

1. 增加任务难度后，格式控制进入中等准确率区间。
2. 短规则摘要仍然显著优于完整长 Skill、等长文本和结构控制。
3. rules-only hidden state 仍比结构控制更接近格式控制。
4. 当前第11层简单余弦或状态范数不能解释逐题行为变化。

### 当前不支持的结论

1. 不能说 rules-only 已经带来稳定能力提升；本轮总体反而下降 2.1 pp。
2. 不能说第11层存在可用于预测 Skill 效果的特征。
3. 不能把 hidden-state 相似度当作因果方向。
4. 不能进行静态权重编辑或据此宣称可解释性机制已经找到。

## 6. 反思与下一步

R71 的任务难度修正解决了“Relevant 任务过于容易”的问题，但也暴露出另一个问题：四个排列之间仍有明显位置偏差，而且 rules-only 的行为变化很小。因此下一步需要同时做两件事：

1. 在同一批难任务上复现 Qwen3-0.6B 和 Qwen2.5-1.5B，检查 rules-only 的轻微负效应是否是模型特异现象；
2. 用任务对而不是单个排列作为统计单位，先计算每个任务的四位置平均差异，再做留出相关和置换检验。

只有当至少两个模型在独立难任务上出现可重复的逐题行为变化，并且 hidden-state 特征超过位置和 baseline margin，才进入激活干预。

## 7. 可复核文件

- 任务：[round71_hard_relevant_four_positions.json](outputs/round71_hard_relevant_four_positions.json)
- 行为结果：[round71_qwen35_hard_behavior.jsonl](outputs/round71_qwen35_hard_behavior.jsonl)
- hidden 状态：[round72_qwen35_hard_rules_hidden.hidden.pt](outputs/round72_qwen35_hard_rules_hidden.hidden.pt)
- hidden 元数据：[round72_qwen35_hard_rules_hidden.metadata.jsonl](outputs/round72_qwen35_hard_rules_hidden.metadata.jsonl)
- hidden 分析：[round72_qwen35_hard_rules_hidden_analysis.json](outputs/round72_qwen35_hard_rules_hidden_analysis.json)
- 关系分析：[round72_qwen35_hard_relation_hidden_analysis.json](outputs/round72_qwen35_hard_relation_hidden_analysis.json)
- 任务生成脚本：[build_round71_hard_relevant.py](../../build_round71_hard_relevant.py)
- hidden 采集脚本：[round65_rules_hidden.py](../../round65_rules_hidden.py)
