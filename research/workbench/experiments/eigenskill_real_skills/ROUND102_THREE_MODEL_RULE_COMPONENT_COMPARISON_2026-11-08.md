# ROUND102：三模型短规则成分横向复核

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct、Qwen3-0.6B、Qwen3.5-0.8B  
精度：BF16，无量化，无训练，无权重修改  
任务：ROUND81 的 24 个全新任务对、96 道 Relevant 任务  
条件：格式控制、完整短规则、结构中性控制、六种逐句删除

## 1. 完整规则的横向结果

| 模型 | Format | Rules-full | Rules−Format |
|---|---:|---:|---:|
| Qwen2.5-1.5B | 67.7% | 84.4% | **+16.7 pp** |
| Qwen3-0.6B | 88.5% | 89.6% | +1.0 pp |
| Qwen3.5-0.8B | 90.6% | 93.8% | +3.1 pp |

这与 ROUND85 的三模型行为结果一致：Qwen2.5 是当前唯一出现明显短规则增益的模型。

## 2. 逐句删除结果

以下数值是删除某一成分相对完整规则的任务对均值差。区间使用 24 个任务对 bootstrap，主要用于描述不确定性，不能把贴近 0 的边界解释成精确等效。

| 删除成分 | Qwen2.5 | Qwen3 | Qwen3.5 |
|---|---:|---:|---:|
| 收集证据 | +0.0 pp [−3.1,+3.1] | +2.1 pp [0.0,+5.2] | +2.1 pp [0.0,+5.2] |
| 复现问题 | +1.0 pp [0.0,+3.1] | +1.0 pp [0.0,+3.1] | −2.1 pp [−5.2,0.0] |
| 检查最近变化 | +1.0 pp [0.0,+3.1] | +1.0 pp [0.0,+3.1] | −1.0 pp [−3.1,0.0] |
| 提出假设 | −1.0 pp [−6.2,+3.1] | −1.0 pp [−3.1,0.0] | −1.0 pp [−3.1,0.0] |
| 最小修改测试 | +0.0 pp [0.0,0.0] | +2.1 pp [0.0,+5.2] | +1.0 pp [0.0,+3.1] |
| 验证结果 | +0.0 pp [−3.1,+3.1] | +1.0 pp [0.0,+3.1] | −2.1 pp [−5.2,0.0] |

没有一个成分在三个模型上保持同一方向并形成明显的模型特异性效应。Qwen3.5 的“复现”和“验证”删除出现轻微下降，但 Qwen2.5 和 Qwen3 没有同样模式；Qwen3 的删除证据和最小测试反而轻微上升。

## 3. 结构控制限制

本轮 `structure-control` 使用的是中性重复文本，三模型结果分别为 82.3%、84.4%、85.4%。它没有严格匹配完整 Skill 的 Markdown 结构和 token 长度，因此只作为运行记录，不用于证明规则内容或结构效应。R64 的结构匹配控制仍是评估长文本干扰的有效证据。

## 4. 研究判断

当前证据支持一个更窄但更可靠的结论：

> Qwen2.5 在这批独立 Relevant 任务上能从完整短规则上下文中获益，但把短规则拆成单句后，没有出现稳定的单句必要性。

这可能来自：

- 多个成分之间的冗余；
- 规则作为整体提示了结构化工作模式；
- 任务本身只要求选择最符合诊断流程的答案，无法区分各步骤；
- 规则效果依赖句间关系、顺序和整体上下文，而非孤立句子的语义。

因此，继续对单句 hidden vector 做因果编辑没有充分依据。

## 5. 下一阶段：多步骤过程任务

下一轮把任务从最终四选一改成可评分的多阶段执行任务，每题要求模型依次给出：

1. 已观察证据；
2. 当前假设；
3. 下一步最小测试；
4. 验证结果和完成判断。

在每个阶段设置：无规则、完整规则、错误规则、格式控制，并记录阶段级行为和隐藏状态。只有当某个阶段出现跨任务、跨模型或模型特异的稳定效应，才对该阶段做激活替换。这样可以检验规则是否改变了实际工作流程，而不是只改变最终选项选择。

## 6. 可复核文件

- 行为脚本：[round98_rule_component_behavior.py](../round98_rule_component_behavior.py)
- Qwen2.5：[round98b_qwen25_rule_components.jsonl](outputs/round98b_qwen25_rule_components.jsonl)
- Qwen3：[round100_qwen3_rule_components.jsonl](outputs/round100_qwen3_rule_components.jsonl)
- Qwen3.5：[round101_qwen35_rule_components.jsonl](outputs/round101_qwen35_rule_components.jsonl)
- Qwen2.5 guard：[round98b_qwen25_rule_components_guard.json](outputs/round98b_qwen25_rule_components_guard.json)
- Qwen3 guard：[round100_qwen3_rule_components_guard.json](outputs/round100_qwen3_rule_components_guard.json)
- Qwen3.5 guard：[round101_qwen35_rule_components_guard.json](outputs/round101_qwen35_rule_components_guard.json)
