# ROUND89：三模型未见任务隐藏状态对照

日期：2026-11-08  
实验对象：真实预训练模型，BF16，无量化，无权重修改  
任务池：ROUND81 新生成的 24 个完全未见的 Relevant 任务对，每个任务对包含 4 个答案位置，共 96 道任务。  
条件：`format-control`、`rules-only`、`structure-control`。  
Skill：Superpowers 的真实 `systematic-debugging/SKILL.md`，其中 `rules-only` 只保留短规则版本，`structure-control` 保留结构但替换为中性内容。

## 1. 本轮目的

上一轮行为实验发现，Qwen2.5-1.5B 在两批独立 Relevant 任务上都从短规则中获益，而 Qwen3-0.6B 与 Qwen3.5-0.8B 的收益很小或不稳定。本轮在完全相同的 96 道任务上采集三个模型的隐藏状态，检查：

1. Qwen2.5 的行为收益是否伴随与其他模型不同的状态变化；
2. 高隐藏状态相似度是否只是共同的格式或上下文响应；
3. 是否已经有足够证据进入激活替换或因果干预。

## 2. 数据完整性与运行证据

| 模型 | 状态记录 | GPU guard | 峰值显存 |
|---|---:|---|---:|
| Qwen2.5-1.5B-Instruct | 288 | 通过 | 约 4058 MiB |
| Qwen3-0.6B | 288 | 通过 | 约 2336 MiB |
| Qwen3.5-0.8B | 288 | 通过 | 约 2431 MiB |

每个模型包含 96 道任务 × 3 个条件。运行过程中没有量化、训练、权重编辑或合成模型替代。三个 guard 文件记录了返回码为 0、未被超时或显存保护终止。

## 3. 行为与隐藏状态结果

以下准确率来自同一任务池的行为结果，隐藏状态分析取第 11 层作为跨轮次对照层。余弦是逐任务、逐条件计算后取均值。

| 模型 | Format | Rules | Rules−Format | Structure | Rules/Format 余弦 | Rules/Structure 余弦 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-1.5B | 67.7% | 84.4% | **+16.7 pp** | 39.6% | 0.9930 | 0.9871 |
| Qwen3-0.6B | 88.5% | 89.6% | +1.0 pp | 34.4% | 0.9948 | 0.9798 |
| Qwen3.5-0.8B | 90.6% | 93.8% | +3.1 pp | 39.6% | 0.9692 | 0.9542 |

Qwen2.5 的 +16.7 个百分点与此前独立行为复现一致；另外两个模型在同一任务池上没有出现同等幅度的收益。这个结果继续支持“模型 × 短规则”的行为交互候选，但仍然是受控 Relevant 任务上的证据。

隐藏状态方面，三个模型的 `rules-only` 与 `format-control` 都高度相似，尤其是 Qwen2.5 和 Qwen3 的余弦分别为 0.9930 和 0.9948。Qwen3.5 的相似度较低，但仍为 0.9692。当前数据不支持把一个固定的、方向明显分离的 Skill 特征当作解释。

## 4. 这轮结果能说明什么

### 4.1 行为层面出现了更具体的交互候选

Qwen2.5 在 R76 的 12 个任务对上获得 +8.3 pp，在 R81 的 24 个全新任务对上获得 +16.7 pp，且第二批任务的任务对 bootstrap 区间为 [+3.1, +31.2] pp。Qwen3 与 Qwen3.5 在相同未见任务上的增益分别为 +1.0 pp 和 +3.1 pp。

这比早期仅有单批少量任务的结果更强，但仍不能推出一般性的模型权重机制。任务是依据 `systematic-debugging` 规则构造的研究探针，尚未等价于外部自然任务基准。

### 4.2 隐藏状态相似性不能作为机制证据

Qwen2.5 的行为收益最大，但其 rules/format 余弦并没有比 Qwen3 更低，反而同样接近 1。这说明：

- 规则带来的有效变化可能是低幅度的局部坐标变化；
- 最终答案选择可能对小变化很敏感；
- 或者余弦把真正有用的低维变化淹没在大背景状态中。

因此，余弦相似度只能描述状态接近程度，不能证明状态差异具有 Skill 特异性，更不能证明它是因果方向。

### 4.3 结构控制仍然是强干扰基线

三个模型的 `structure-control` 准确率都落到约 34%～40%，显著低于 `format-control` 和 `rules-only`。这与前几轮一致：长文本、结构和额外上下文自身会改变模型行为。后续所有“规则收益”都必须相对 `format-control`，并继续报告 `structure-control`，不能只比较完整 Skill 与无 Skill。

## 5. 当前不能声称的结论

本轮没有证明：

1. Qwen2.5 中存在一个可分离的 `systematic-debugging` 方向；
2. 隐藏状态差异能够预测逐题收益；
3. 替换或放大某个激活方向能够提升规则执行；
4. 该行为交互已经能泛化到非探针任务；
5. 三个模型之间的差异来自确定的内部电路，而不是预训练、指令格式、答案边界或任务分布差异。

## 6. 下一步：逐题预测，再做最小因果干预

进入激活替换前，先做一项严格的预测检验：

对于每个任务对，定义

\[
\Delta_i = \mathrm{margin}_{rules,i}-\mathrm{margin}_{format,i}
\]

并用隐藏状态特征预测 `\Delta_i` 或规则条件是否答对。特征应至少包括：

- 每层 `rules−format` 的差分范数；
- 与格式基线的余弦；
- 最终位置的 hidden difference；
- 基线 margin、输入长度、答案位置等非神经基线；
- 任务对留一交叉验证，而不是在同一任务上拟合和评估。

只有当 Qwen2.5 的隐藏特征在任务对留出评估中显著超过基线，并且这个预测关系在第二批任务上稳定，才进行最小激活干预：

1. 选择预测最强且跨任务稳定的层和位置；
2. 用 `rules−format` 差分做小幅激活替换；
3. 设置等范数随机方向和结构控制方向；
4. 同时测量目标 Relevant 任务、Irrelevant 任务和基础能力保持率；
5. 只在行为改变与方向具有选择性时，讨论因果机制。

## 7. 阶段结论

EigenSkill 当前最可靠的结果是：真实 Skill 的短规则版本在 Qwen2.5-1.5B 上对两批独立的 Relevant 任务产生了重复的正向行为信号，而 Qwen3-0.6B 和 Qwen3.5-0.8B 没有出现同等收益。这构成一个值得做内部机制分析的模型 × Skill 交互候选。

与此同时，隐藏状态与格式控制高度相似，且结构控制会造成强烈退化。当前证据更适合表述为“行为交互已复现，内部表征候选尚未通过预测和干预验证”。下一阶段应围绕 Qwen2.5 的逐题收益做留出预测和最小因果干预，暂缓固定方向权重编辑。

## 8. 可复核文件

- 行为任务池：[round81_unseen_relevant_four_positions.json](outputs/round81_unseen_relevant_four_positions.json)
- Qwen2.5 隐藏状态：[round86_qwen25_unseen_rules_hidden.hidden.pt](outputs/round86_qwen25_unseen_rules_hidden.hidden.pt)
- Qwen3 隐藏状态：[round87_qwen3_unseen_rules_hidden.hidden.pt](outputs/round87_qwen3_unseen_rules_hidden.hidden.pt)
- Qwen3.5 隐藏状态：[round88_qwen35_unseen_rules_hidden.hidden.pt](outputs/round88_qwen35_unseen_rules_hidden.hidden.pt)
- Qwen2.5 分析：[round86_qwen25_unseen_rules_hidden_analysis.json](outputs/round86_qwen25_unseen_rules_hidden_analysis.json)
- Qwen3 分析：[round87_qwen3_unseen_rules_hidden_analysis.json](outputs/round87_qwen3_unseen_rules_hidden_analysis.json)
- Qwen3.5 分析：[round88_qwen35_unseen_rules_hidden_analysis.json](outputs/round88_qwen35_unseen_rules_hidden_analysis.json)
- Qwen2.5 guard：[round86_qwen25_unseen_rules_hidden_guard.json](outputs/round86_qwen25_unseen_rules_hidden_guard.json)
- Qwen3 guard：[round87_qwen3_unseen_rules_hidden_guard.json](outputs/round87_qwen3_unseen_rules_hidden_guard.json)
- Qwen3.5 guard：[round88_qwen35_unseen_rules_hidden_guard.json](outputs/round88_qwen35_unseen_rules_hidden_guard.json)
