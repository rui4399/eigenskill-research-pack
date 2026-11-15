# 第64轮：结构保持中性控制

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R48 的 24 个新任务、四个选项排列，共 96 个排列任务  
条件：`format-control`、`rules-only`、`length-control`、`structure-control`、`full`、`wrong`

## 1. 实验目的

第60–63轮已经显示，完整 Skill 的大幅负效应可以由等长中性文本大体解释。本轮进一步构造 `structure-control`：保留完整 Skill 的标题层级、列表、代码块边界和空行结构，将正文替换为不含任务规则的中性句子，并重新匹配完整 Skill 的 token 长度。

这个控制用于区分三种因素：

1. 单纯 token 数量；
2. Markdown/段落结构；
3. Skill 的具体语义内容。

## 2. 实验规模与运行状态

- 每个模型：96 个任务 × 6 个条件 = 576 条记录；
- 三个模型合计：1728 条条件记录；
- 每个模型均通过 GPU guard；
- 峰值显存：Qwen3-0.6B 约 3187 MiB，Qwen2.5-1.5B 约 5213 MiB，Qwen3.5-0.8B 约 4622 MiB；
- 全部使用本地 BF16 预训练模型。

## 3. 总体结果

| 模型 | format | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 79.2% | 85.4% | 35.4% | 37.5% | 32.3% | 34.4% |
| Qwen2.5-1.5B | 87.5% | 93.8% | 38.5% | 40.6% | 34.4% | 36.5% |
| Qwen3.5-0.8B | 94.8% | 93.8% | 33.3% | 33.3% | 30.2% | 31.2% |

相对 `format-control` 的总体差值为：

| 模型 | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | +6.2 pp | −43.8 pp | −41.7 pp | −46.9 pp | −44.8 pp |
| Qwen2.5-1.5B | +6.3 pp | −49.0 pp | −46.9 pp | −53.1 pp | −51.0 pp |
| Qwen3.5-0.8B | −1.0 pp | −61.5 pp | −61.5 pp | −64.6 pp | −63.5 pp |

## 4. 关系分层结果

下表是各关系层的正确率。每层包含 8 个原始任务对和四个排列。

### Qwen3-0.6B

| 关系 | format | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|---:|
| Relevant | 81.2% | 87.5% | 31.2% | 34.4% | 31.2% | 31.2% |
| Irrelevant | 78.1% | 81.2% | 25.0% | 31.2% | 25.0% | 21.9% |
| Conflicting | 78.1% | 87.5% | 50.0% | 46.9% | 40.6% | 50.0% |

### Qwen2.5-1.5B

| 关系 | format | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|---:|
| Relevant | 81.2% | 87.5% | 37.5% | 40.6% | 37.5% | 37.5% |
| Irrelevant | 90.6% | 96.9% | 21.9% | 25.0% | 25.0% | 21.9% |
| Conflicting | 90.6% | 96.9% | 56.2% | 56.2% | 40.6% | 50.0% |

### Qwen3.5-0.8B

| 关系 | format | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|---:|
| Relevant | 96.9% | 96.9% | 34.4% | 34.4% | 34.4% | 37.5% |
| Irrelevant | 93.8% | 87.5% | 18.8% | 18.8% | 12.5% | 18.8% |
| Conflicting | 93.8% | 96.9% | 46.9% | 46.9% | 43.8% | 37.5% |

## 5. 主要结果

### 5.1 结构控制没有恢复基线

保留 Markdown 结构并替换语义后，三个模型的 `structure-control` 仍然大幅低于 `format-control`，且数值通常贴近 `length-control` 和 `full`。例如：

- Qwen3-0.6B：`structure-control` −41.7 pp，`full` −46.9 pp；
- Qwen2.5-1.5B：`structure-control` −46.9 pp，`full` −53.1 pp；
- Qwen3.5-0.8B：`structure-control` −61.5 pp，`full` −64.6 pp。

因此，当前完整 Skill 的负效应不能主要归因于其中的具体 debugging 语义。长文本和文档形态本身已经足以产生大部分变化。

### 5.2 具体语义的额外效应目前很小且不稳定

`full` 与 `structure-control` 的总体差值分别为 −5.2、−6.3 和 −3.1 pp。关系分层中也没有跨模型、跨关系的一致方向。这个差值可能来自残余长度误差、具体词汇、结构替换造成的分布差异或任务噪声，不能称为稳定的 Skill 语义效应。

### 5.3 短规则摘要仍与长文档呈现完全不同的行为

`rules-only` 在 Qwen3-0.6B、Qwen2.5-1.5B 上高于格式基线，在 Qwen3.5-0.8B 上基本持平。与此同时，三个模型的长文本控制都严重下降。说明短规则提示与完整 Skill 文档并不是同一个干预量：前者至少没有触发相同级别的选项评分破坏，后者则明显改变了模型决策。

## 6. bootstrap 结果的解释

`outputs/round63_structure_bootstrap.json` 使用 20,000 次任务对 bootstrap，每个关系层仍只有 8 个原始任务对。结构控制的估计与 `length-control`、`full` 大体重合。例如 Relevant 层：

- Qwen3-0.6B：structure −46.9 pp，95% CI [−62.5, −31.2]；full −50.0 pp，CI [−68.8, −25.0]；
- Qwen2.5-1.5B：structure −40.6 pp，CI [−62.5, −15.6]；full −43.8 pp，CI [−65.6, −15.6]；
- Qwen3.5-0.8B：structure −62.5 pp，CI [−78.1, −46.9]；full −62.5 pp，CI [−81.2, −43.8]。

这些区间支持“结构控制和完整 Skill 同属强干扰条件”的描述，但不能把剩余的几百分点差异解释为语义因果效应。

## 7. 对后续内部机制实验的影响

当前不应直接把完整 Skill 与格式基线的 hidden-state 差异当成 Skill 功能表征。完整 Skill 改变了大量上下文统计和文档结构，R42–R58 中的表征差异可能混合了这些效应。

如果继续做内部分析，应使用短规则摘要作为主要 Skill 条件，并以长度、结构匹配的中性文本作为对照；否则提取到的方向很可能主要编码上下文负担。

## 8. 下一步

下一轮转向短规则摘要：

1. 用 `rules-only` 与等结构中性摘要收集逐题 hidden state；
2. 只在 Relevant 任务上预测“规则是否改变了 margin/选择”；
3. 用 Irrelevant 和 Conflicting 任务作为负迁移对照；
4. 先做跨任务留出预测，再考虑多 token 激活替换；
5. 暂停静态权重编辑，除非短规则条件下出现可复现的行为增益和内部预测信号。

## 9. 可复核文件

- 报告数据：[round63_qwen3_structure.jsonl](outputs/round63_qwen3_structure.jsonl)、[round63_qwen25_structure.jsonl](outputs/round63_qwen25_structure.jsonl)、[round63_qwen35_structure.jsonl](outputs/round63_qwen35_structure.jsonl)
- bootstrap：[round63_structure_bootstrap.json](outputs/round63_structure_bootstrap.json)
- 运行脚本：[run_round63_structure_control.py](../../run_round63_structure_control.py)
- 分析脚本：[analyze_control_bootstrap.py](../../analyze_control_bootstrap.py)
- GPU guard：`outputs/round63_qwen3_structure_guard.json`、`outputs/round63_qwen25_structure_guard.json`、`outputs/round63_qwen35_structure_guard.json`
