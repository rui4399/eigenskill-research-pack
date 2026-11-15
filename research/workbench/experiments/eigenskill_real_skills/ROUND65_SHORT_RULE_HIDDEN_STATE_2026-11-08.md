# 第65轮：短规则摘要与结构控制的隐藏状态探索

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R48 中 8 个 Relevant 原始任务的四个排列，共 32 个排列任务  
条件：`format-control`、`rules-only`、`structure-control`

## 1. 实验目的

第64轮表明，完整 Skill 和结构保持中性文本都会造成大幅行为退化。第65轮先在一个模型上采集三种条件的逐题隐藏状态，检查短规则摘要是否与格式控制保持更接近的内部表征。

这是一轮探索性采集，不包含激活替换，也不把余弦相似度解释为因果证据。

## 2. 运行结果

- 32 个排列任务；
- 3 个条件；
- 96 组隐藏状态；
- 层范围：embedding 输出至第24层；
- 通过 GPU guard，峰值显存约 2374 MiB / 8151 MiB。

## 3. 行为读数

| 条件 | 正确率 |
|---|---:|
| format-control | 96.9% |
| rules-only | 96.9% |
| structure-control | 34.4% |

短规则摘要在这批 Relevant 任务上保持了格式基线；结构控制复现了第64轮的强退化。

## 4. 第11层隐藏状态余弦

| 比较 | 平均余弦 |
|---|---:|
| rules-only vs format-control | 0.970 |
| structure-control vs format-control | 0.947 |
| rules-only vs structure-control | 0.954 |

这个结果与“短规则摘要更接近格式控制”相容，但差异不大，不能仅凭余弦证明规则特异性。

## 5. 一个需要警惕的评分现象

本轮三个条件的平均 margin 分别为：format-control 0.718、rules-only 0.776、structure-control 1.411。结构控制虽然 margin 更大，但正确率显著更低。这说明当前逐选项 token 平均 log-prob 的 margin 标度会受到参考上下文改变，不能直接把 margin 大小解释成模型更有信心或能力更强。

因此后续 hidden-state 预测必须优先使用：

- 是否答对；
- 相对于同题格式条件的正确性变化；
- 经过条件内校准的 margin；
- 与输入长度、位置和条件的基线比较。

不能直接比较不同条件的原始 margin 数值。

## 6. 当前判断

这一轮没有发现新的因果机制，只提供了两个可复核观察：

1. 短规则摘要在行为上没有复现长文档干扰；
2. 短规则摘要的隐藏状态在第11层比结构控制更接近格式控制，但仍需跨模型、跨关系和留出任务复现。

尤其不能把 0.970 的余弦说成 Skill 方向，也不能因为结构控制的 margin 更大就说它形成了某种有害能力方向。

## 7. 下一步

对同一协议加入 Qwen3-0.6B 和 Qwen2.5-1.5B；然后在 Relevant、Irrelevant、Conflicting 三种关系上，用条件内标准化后的逐题指标做留出预测。只有当短规则条件的表征能预测独立任务上的行为变化，才考虑多 token 激活干预。

## 8. 可复核文件

- hidden 状态：[round65_qwen35_rules_hidden.hidden.pt](outputs/round65_qwen35_rules_hidden.hidden.pt)
- 元数据：[round65_qwen35_rules_hidden.metadata.jsonl](outputs/round65_qwen35_rules_hidden.metadata.jsonl)
- 摘要：[round65_qwen35_rules_hidden.summary.json](outputs/round65_qwen35_rules_hidden.summary.json)
- 分析：[round65_qwen35_rules_hidden_analysis.json](outputs/round65_qwen35_rules_hidden_analysis.json)
- 采集脚本：[round65_rules_hidden.py](../../round65_rules_hidden.py)
- GPU guard：`outputs/round65_qwen35_rules_hidden_guard.json`
