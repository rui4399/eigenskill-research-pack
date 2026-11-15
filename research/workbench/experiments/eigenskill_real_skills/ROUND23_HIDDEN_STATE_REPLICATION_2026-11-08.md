# 第二十三轮：隐藏状态跨任务复现（Qwen3-0.6B）

本轮完全更换第二十二轮题目，仍使用 48 道任务，分为 uncertainty 与 operations 两类。提取 Qwen3-0.6B BF16 的第 7、14、21、28 层最后位置隐藏状态，并用 24 个基础题族留一族出预测逐题改善。

## 结果

| 规则版本 | V22 hidden AUC | V22 margin+类别 AUC | V23 hidden AUC | V23 margin+类别 AUC |
|---|---:|---:|---:|---:|
| unknown-only | .450 | .950 | .492 | .413 |
| non-unknown-only | .778 | .704 | .813 | .575 |

`improved` 表示规则条件答对而 format-control 条件答错。V23 中 unknown-only 有 6/48 道改善并伴随 4 道退化，non-unknown-only 有 8/48 道改善并伴随 2 道退化。

## 结论

`non-unknown-only` 的隐藏特征在 V22 和 V23 都超过对应的 margin + 类别基线，AUC 分别为 .778 和 .813。这是目前最稳定的内部表征候选：操作完整性规则带来的逐题行为变化，可能在中间层和后段层留下可预测的状态差异。

`unknown-only` 没有出现同样稳定的结果，V22 AUC .450，V23 AUC .492，接近随机水平。它的行为收益可能主要由显式输出决策和题目语义触发，尚未看到可跨任务复用的最后位置隐藏特征。

这仍然不是因果证据。隐藏特征是事后按规则条件提取的，且只使用最后位置；AUC 尚未做置换显著性检验，也没有排除选项位置和 token 对齐造成的表征差异。

## 下一步

1. 对 V22、V23 合并结果做任务族级 permutation test，检验 non-unknown-only 的 AUC 是否显著超过基线。
2. 提取问题末尾和每个选项末尾的隐藏状态，检查最后位置效应。
3. 对 non-unknown-only 的候选层做 activation patching，并设置等范数随机方向和类别交叉任务对照。
4. 只在 patching 能改变 operations 行为而不改变 uncertainty 行为时，才把它写成规则相关的因果表征。

## 原始文件

- [V23 诊断任务](../../project_tracker_v23_diagnostic_tasks.json)
- [V23 逐题结果](./outputs/diagnostic_v23_hidden_qwen3_06.jsonl)
- [V23 隐藏状态](./outputs/diagnostic_v23_hidden_qwen3_06.hidden.pt)
- [V23 聚合分析](./outputs/diagnostic_v23_hidden_analysis.json)
- [V23 GPU guard](./outputs/diagnostic_v23_hidden_qwen3_06_guard.json)

## 任务族级置换检验

对逐题改善标签做 300 次置换，保持留一题族评估流程不变。

| 数据集 | 规则 | 观测 AUC | 置换均值 | 置换 95% 分位 | AUC≥观测的置换比例 |
|---|---|---:|---:|---:|---:|
| V22 | unknown-only | .450 | .489 | .737 | .618 |
| V22 | non-unknown-only | .778 | .477 | .704 | .013 |
| V23 | unknown-only | .492 | .463 | .746 | .432 |
| V23 | non-unknown-only | .813 | .475 | .744 | .017 |

两个独立任务集的 `non-unknown-only` 隐藏预测都超过随机置换，置换比例约为 .013 和 .017。由于每轮只有 48 道题、置换次数为 300，这应作为筛选性统计证据，后续需要更多任务和预先固定的分析流程。`unknown-only` 没有超过置换分布。

置换原始结果：[hidden_permutation_v23.json](./outputs/hidden_permutation_v23.json)。
