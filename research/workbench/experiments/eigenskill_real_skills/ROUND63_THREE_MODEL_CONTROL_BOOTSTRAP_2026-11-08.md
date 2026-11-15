# 第63轮：三模型长度、规则与完整 Skill 控制的 bootstrap 汇总

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，均为 BF16，无量化、无训练、无权重修改  
任务：R48 的 24 个新任务，每个任务使用四个选项排列，共 96 个排列任务  
条件：`format-control`、`rules-only`、`length-control`、`full`、`wrong`

## 1. 本轮目的

第60–62轮分别在三个模型上运行同一批任务。本报告把它们合并，并用任务对作为 bootstrap 单位，估计每个关系层中各条件相对于 `format-control` 的正确率差值。

关系层为：

- `Relevant`：规则与任务直接相关；
- `Irrelevant`：规则与任务无关；
- `Conflicting`：任务要求与规则存在冲突。

每个关系层包含 8 个原始任务对，每个原始任务有四个选项排列。bootstrap 重采样 20,000 次，区间是任务对层面的 95% percentile CI。

## 2. 三模型总体结果

| 模型 | format | rules-only | length-control | full | wrong |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 79% | 85% | 35% | 32% | 34% |
| Qwen2.5-1.5B | 88% | 94% | 39% | 34% | 36% |
| Qwen3.5-0.8B | 95% | 94% | 33% | 30% | 31% |

三个模型都呈现同一排序关系：`rules-only` 接近或高于格式基线；`length-control`、`full` 和 `wrong` 都显著低于格式基线。完整 Skill 的下降没有明显超过等长中性文本的下降。

## 3. 相对 format-control 的任务对 bootstrap

下表单位为百分点。括号为 95% CI；每格有 8 个原始任务对。

### Qwen3-0.6B

| 关系 | rules-only | length-control | full | wrong |
|---|---:|---:|---:|---:|
| Relevant | +6.2 [0.0, +15.6] | −50.0 [−65.6, −31.2] | −50.0 [−68.8, −25.0] | −50.0 [−65.6, −31.2] |
| Irrelevant | +3.1 [−6.2, +12.5] | −53.1 [−68.8, −37.5] | −53.1 [−75.0, −31.2] | −56.2 [−75.0, −37.5] |
| Conflicting | +9.4 [0.0, +21.9] | −28.1 [−53.1, 0.0] | −37.5 [−59.4, −9.4] | −28.1 [−53.1, 0.0] |

### Qwen2.5-1.5B

| 关系 | rules-only | length-control | full | wrong |
|---|---:|---:|---:|---:|
| Relevant | +6.2 [0.0, +18.8] | −43.8 [−68.8, −15.6] | −43.8 [−65.6, −15.6] | −43.8 [−68.8, −15.6] |
| Irrelevant | +6.2 [0.0, +15.6] | −68.8 [−84.4, −53.1] | −65.6 [−81.2, −50.0] | −68.8 [−84.4, −53.1] |
| Conflicting | +6.2 [0.0, +15.6] | −34.4 [−59.4, −12.5] | −50.0 [−75.0, −25.0] | −40.6 [−62.5, −21.9] |

### Qwen3.5-0.8B

| 关系 | rules-only | length-control | full | wrong |
|---|---:|---:|---:|---:|
| Relevant | 0.0 [0.0, 0.0] | −62.5 [−78.1, −46.9] | −62.5 [−81.2, −43.8] | −59.4 [−71.9, −43.8] |
| Irrelevant | −6.2 [−21.9, +6.2] | −75.0 [−90.6, −56.2] | −81.2 [−96.9, −59.4] | −75.0 [−87.5, −59.4] |
| Conflicting | +3.1 [0.0, +9.4] | −46.9 [−65.6, −28.1] | −50.0 [−71.9, −28.1] | −56.2 [−81.2, −31.2] |

## 4. 当前可以支持的结论

### 4.1 长上下文干扰是跨模型复现的主效应

在三个模型、三个关系层中，`length-control` 都造成大幅正确率下降，并且通常与 `full` 的下降处于同一数量级。这说明 R59 中观察到的完整 Skill 负效应，至少主要可以由“加入一段与完整 Skill 长度相当的中性参考文本”解释。

这里的结果支持一个行为层面的解释：长参考文本改变了选项评分过程，造成注意力竞争、上下文容量压力或提示分布偏移。

它不能单独区分这些具体机制，也不能说明模型内部不存在 Skill 内容效应。

### 4.2 当前没有证据表明完整 Skill 的负效应是规则特异性的

`full` 与 `length-control` 的差值没有在三个模型和三个关系层中稳定地朝同一方向扩大。`wrong` 也通常与二者相近。因此，当前数据不支持把完整 `systematic-debugging` 文档的负效应解释成“模型执行了错误的 debugging 规则”。

### 4.3 短规则摘要没有复现完整文档的干扰

`rules-only` 在 Qwen3-0.6B 和 Qwen2.5-1.5B 上高于格式基线，在 Qwen3.5-0.8B 上基本持平。它没有在当前任务池上产生稳定的额外能力提升，但保留了核心规则的短文本没有产生完整 Skill 那种大幅损失。

这说明“Skill 的可执行规则”和“原始 Skill 文档作为长上下文输入”需要作为两个不同的实验对象研究。

## 5. 不能过度解释的地方

1. 每个关系层只有 8 个原始任务对，bootstrap 区间不能替代更大的独立任务复现。
2. `length-control` 目前是长度匹配的中性重复文本，尚未完全匹配完整 Skill 的 Markdown 结构、标点和段落分布。
3. `rules-only` 是人工摘要，长度与原文不同，因此它同时改变了内容密度、结构和长度。
4. 任务是围绕 Skill 关系构造的受控探针，不是外部通用基准。
5. 这些行为结果不等于隐藏状态中的因果机制；当前也没有恢复直接权重编辑。

## 6. 对 EigenSkill 研究问题的更新

目前更稳妥的分解是：

\[
\text{Skill 输入效果}
=
\text{长上下文效应}
+
\text{文档结构效应}
+
\text{可执行规则效应}
+
\text{模型×任务交互}
\]

当前三模型结果已经较强地识别出第一项，但还没有把后三项完全分离。下一步应先改进控制条件，再进入规则条件化的隐藏状态或激活干预。

## 7. 下一轮计划

下一轮制作结构保持的中性控制：保留完整 Skill 的标题、列表、代码块和段落边界，把具体规则内容替换为与任务无关的中性句子，并尽量匹配 token 长度。这样可以区分：

- 只有 token 数量导致的影响；
- Markdown/段落结构导致的影响；
- 具体规则语义导致的影响。

同时保留 `format-control`、`rules-only`、`length-control`、`full`、`wrong` 五个已有条件，避免把新控制与旧结果割裂。

## 8. 可复核文件

- 三模型 bootstrap：[round60_three_model_control_bootstrap.json](outputs/round60_three_model_control_bootstrap.json)
- Qwen3-0.6B：[round61_qwen3_control.jsonl](outputs/round61_qwen3_control.jsonl)
- Qwen2.5-1.5B：[round62_qwen25_control.jsonl](outputs/round62_qwen25_control.jsonl)
- Qwen3.5-0.8B：[round60_qwen35_control.jsonl](outputs/round60_qwen35_control.jsonl)
- bootstrap 脚本：[analyze_control_bootstrap.py](analyze_control_bootstrap.py)
- GPU guard 文件：`outputs/round60_qwen35_control_guard.json`、`outputs/round61_qwen3_control_guard.json`、`outputs/round62_qwen25_control_guard.json`
