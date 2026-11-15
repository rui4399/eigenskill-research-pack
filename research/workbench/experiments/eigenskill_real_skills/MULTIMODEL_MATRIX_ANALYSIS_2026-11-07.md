# 三模型 × 十 Skill 配对矩阵分析

本报告使用已经完成的三个模型批次，不重新运行 GPU。每个模型包含同一批 10 个 Skill、24 个任务、`format-control` 和 `skill` 两个条件。分析单位是同一 Skill–任务配对的差值：

```text
delta_accuracy = accuracy(skill) - accuracy(format-control)
delta_margin   = margin(skill) - margin(format-control)
```

为避免把 240 行当作独立样本，置信区间按任务 ID 做簇 bootstrap。当前 Skill–任务的 Relevant/Irrelevant/Conflicting 标签尚未建立，因此本报告将差异称为条件效应，不直接命名为能力适配。

## 输出

- [multimodel10_matrix.matrix.json](./outputs/multimodel10_matrix.matrix.json)
- [multimodel10_matrix.paired.jsonl](./outputs/multimodel10_matrix.paired.jsonl)
- [multimodel10_matrix.summary.json](./outputs/multimodel10_matrix.summary.json)
- 分析脚本：[analyze_multimodel_matrix.py](../../analyze_multimodel_matrix.py)

共得到 30 个模型–Skill 单元和 720 个逐题配对差值。

## 主要发现

矩阵中已经出现模型–Skill 交互的候选模式。以 accuracy 差值为例，有多个 Skill 在 Qwen3-0.6B 上为负、在 Qwen2.5-1.5B 上为正：

| Skill SHA256 前缀 | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `48d2b24366` | -0.083 | +0.042 | +0.042 |
| `8389b129ab` | -0.125 | +0.042 | +0.042 |
| `a49c80db13` | -0.125 | +0.083 | 0.000 |
| `a9096751f7` | -0.208 | +0.167 | -0.042 |
| `ce990a4ea0` | -0.167 | +0.042 | 0.000 |

这与模型–Skill 交互假设相容，但还不能证明交互项显著，因为当前每个 Skill 只有 24 个任务，而且任务域和 Skill 相关性尚未外部标注。

另一个稳定现象是 Qwen3-0.6B 在这批 Skill 上的 accuracy 差值大多为负，而 Qwen2.5-1.5B 多数为正；Qwen3.5-0.8B 的效应较小且正负混合。模型平均能力和 Skill 条件效应需要分开建模。

## 统计限制

当前 24 个任务被每个 Skill 重复使用，因此任务之间存在配对相关性；Skill 之间也不是完全独立。现有 bootstrap 已按任务聚类，但还没有足够任务支持可靠的 Skill 级泛化结论。

此外，当前 10 个 Skill 并没有逐任务的 Relevant、Irrelevant、Conflicting 外部标签。无关 Skill 的负效应可能反映上下文干扰，不能直接解释为模型不具备该 Skill。

## 下一步

1. 建立 Skill–任务关系标注：Relevant、Irrelevant、Conflicting；
2. 对三个模型使用同一批标注任务，重新计算分层效应；
3. 对模型–Skill 矩阵做留出 Skill 和留出任务评估；
4. 用低秩模型与简单加性模型比较预测误差；
5. 只对交互效应强、且在未见任务上复现的 Skill 做隐藏状态分析；
6. Qwen3-1.7B 使用更小批次和更短上下文运行，避免把显存限制误认为行为结果。

当前结果已经足以支持继续研究模型–Skill 交互，但不足以支持权重编辑或因果激活替换。
