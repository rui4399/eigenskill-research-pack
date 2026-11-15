# 第57轮：Relevant 与 Irrelevant 过程表征的关系级分析

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
Skill：真实 `systematic-debugging`，对照 `verification-before-completion`

## 1. 实验目的

R56 在 R41 独立行为任务上发现，Qwen3.5-0.8B 对完整 `systematic-debugging` 文本的 Relevant 与 Irrelevant 交互残差方向不同。R57 采集同一模型、同一任务池的过程轨迹，检验 `full - format-control` 隐藏状态差是否包含任务关系信息。

## 2. 实验设计

- Relevant 16 个原始题对；
- Irrelevant 16 个原始题对；
- 每个题对使用 shift-0 版本，避免把四个排列当成独立样本；
- `format-control`、真实 `full`、真实 `wrong` 三种条件；
- 三个阶段：事实证据、下一步诊断/验证动作、结论条件；
- 第 6、11、17、23 层末端隐藏状态；
- 共 32 个任务、288 条轨迹记录、384 个隐藏状态向量；
- 通过 GPU guard，峰值显存约 4293 MiB / 8151 MiB。

每个题对的关系特征定义为：

\[
u_{t,l,k}=h_{t,l,k}^{full}-h_{t,l,k}^{format}
\]

其中 `t` 是题对，`l` 是层，`k` 是阶段。分类使用留一题对最近质心，避免训练和评估使用同一题对。

## 3. 主要结果

| 层 | 阶段 | 留一题对分类准确率 | 平衡标签置换 p 值 |
|---:|---:|---:|---:|
| 6 | 1 | 59.4% | 0.26 |
| 6 | 2 | 65.6% | 0.09 |
| 6 | 3 | 62.5% | 0.17 |
| 11 | 1 | 62.5% | 0.16 |
| 11 | 2 | 65.6% | 0.10 |
| 11 | 3 | 56.3% | 0.40 |
| 17 | 1 | 56.3% | 0.34 |
| 17 | 2 | 75.0% | 0.01 |
| 17 | 3 | 65.6% | 0.09 |
| 23 | 1 | 56.3% | 0.36 |
| 23 | 2 | **75.0%** | **0.0082** |
| 23 | 3 | 68.8% | 0.0424 |

置换检验保持 16 个 Relevant 与 16 个 Irrelevant 标签平衡，使用 5,000 次随机重排。第 17/23 层阶段 2 是最强的关系区分位置，但这里同时扫描了 12 个层 × 阶段组合，因此表中的 p 值属于探索性结果，尚未做多重比较校正，也没有独立数据验证。

## 4. 表征差异的具体形态

在最强的第 23 层阶段 2：

| 关系 | `full-format` 平均范数 | 组内方向余弦均值 | `wrong-format` 平均范数 |
|---|---:|---:|---:|
| Irrelevant | 5.576 | 0.537 | 6.121 |
| Relevant | 5.148 | 0.478 | 5.246 |

Relevant 的目标变化向量平均范数略小，且组内方向一致性更低；Irrelevant 的变化更集中。这与行为结果相容：模型在 Relevant 任务上受到完整 Skill 的损伤方式更依赖具体任务，而 Irrelevant 条件下可能存在较共同的上下文响应。

这只是相关性解释。它不能说明第 23 层阶段 2 的方向就是造成行为退化的因果方向。

## 5. 当前判断

R57 首次在行为选择过的模型–任务关系对象上，找到一个具有留出性质的关系级隐藏状态候选：第 17/23 层阶段 2 的 `full-format` 差能够在 32 个题对上区分 Relevant 与 Irrelevant，留一题对准确率为 75%。

证据仍处于候选阶段，原因是：

1. 只有一个模型、一个 Skill 和 32 个题对；
2. 关系分类标签来自研究者设计的任务关系；
3. 最优层和阶段是在同一数据上扫描后选出的；
4. 只做了关系分类，还没有预测逐题行为改善/退化；
5. 没有进行激活替换，因此还没有因果证据。

因此，当前结论应写成：**执行阶段 2 的隐藏状态差异包含关系信息的候选信号**，不能写成已经定位了 Skill 电路。

## 6. 下一步

下一轮固定第 23 层阶段 2，不再在同一批数据上挑选最优层。使用未参与 R57 的新 Relevant/Irrelevant 任务，做三项验证：

1. 在新题对上测试最近质心分类能否保持高于 50%；
2. 预测 `full` 相对 `format-control` 的逐题退化标签，和 margin、位置、长度基线比较；
3. 只有关系分类和行为预测都能在新任务上保留，再做第 23 层阶段 2 的多 token 激活替换，并以随机等范数替换为对照。

## 7. 可复核文件

- 隐藏状态：[round57_qwen35_relation_hidden.hidden.pt](outputs/round57_qwen35_relation_hidden.hidden.pt)
- 轨迹记录：[round57_qwen35_relation_hidden.jsonl](outputs/round57_qwen35_relation_hidden.jsonl)
- 元数据：[round57_qwen35_relation_hidden.meta.json](outputs/round57_qwen35_relation_hidden.meta.json)
- 分析：[round57_relation_hidden_analysis.json](outputs/round57_relation_hidden_analysis.json)
- 分析脚本：[analyze_round57_relation_hidden.py](../analyze_round57_relation_hidden.py)
- 行为交互报告：[ROUND56_TASK_RELATION_INTERACTION_BOOTSTRAP_2026-11-08.md](ROUND56_TASK_RELATION_INTERACTION_BOOTSTRAP_2026-11-08.md)
