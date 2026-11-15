# 第79轮：三模型难 Relevant hidden-state 横向比较

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R71 的 12 个难 Relevant 任务、四个排列，共 48 个排列任务/模型  
条件：`format-control`、`rules-only`、`structure-control`

## 1. 实验目的

第76轮在行为层面发现模型分歧：Qwen2.5-1.5B 从短规则摘要中获得 +8.3 pp，而 Qwen3-0.6B 和 Qwen3.5-0.8B 分别下降 4.2 pp 和 2.1 pp。本轮采集三模型同一批任务的 hidden state，检查这种分歧是否对应简单的状态相似度模式。

## 2. 行为和第11层状态汇总

| 模型 | format | rules-only | 规则差值 | structure | rules/format 余弦 | structure/format 余弦 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 66.7% | 62.5% | −4.2 pp | 29.2% | 0.995 | 0.979 |
| Qwen2.5-1.5B | 83.3% | 91.7% | **+8.3 pp** | 33.3% | 0.991 | 0.976 |
| Qwen3.5-0.8B | 79.2% | 77.1% | −2.1 pp | 39.6% | 0.970 | 0.922 |

三个模型都表现出规则摘要状态接近格式状态、结构控制状态更远的共同模式，但只有 Qwen2.5 出现行为增益。因此“状态接近格式基线”本身不能解释规则收益。

## 3. 第11层逐题相关

每个排列任务计算：

\[
\Delta y_i = y_i(\mathrm{rules\text{-}only})-y_i(\mathrm{format})
\]

然后将 hidden-state 特征与 \(\Delta y_i\) 做探索性 Pearson 相关。

| 模型 | 规则/格式余弦与 \(\Delta y\) | 规则/格式 L2 差与 \(\Delta y\) | 结构/格式余弦与结构行为差 |
|---|---:|---:|---:|
| Qwen3-0.6B | +0.174 | −0.198 | −0.301 |
| Qwen2.5-1.5B | −0.395 | +0.368 | −0.549 |
| Qwen3.5-0.8B | +0.137 | −0.205 | −0.151 |

这些相关方向并不一致。特别是 Qwen2.5 的行为增益模型，其规则/格式余弦相关为负，而两个无增益模型为正。这说明简单的“状态更接近基线”没有捕获模型 × Skill 交互。

## 4. 结果解释

### 4.1 已经排除的简单解释

Qwen2.5 的规则收益不能简单解释为：

- 规则状态更接近格式状态；
- 规则状态偏移范数更大；
- 规则状态位于某个所有模型共享的固定层。

这些量在三模型之间没有形成一致的行为映射。

### 4.2 仍然可能的解释

Qwen2.5 的规则收益可能来自：

1. 特定任务中某些决策边界被规则文本移动；
2. 规则条件改变了少数选项之间的相对 log-prob，而不是整体隐藏状态方向；
3. 模型的已有知识和规则摘要之间存在模型特异的词汇或程序匹配；
4. 12 个任务对仍然太少，+8.3 pp 可能是任务构成偶然性。

第79轮不能在这些解释之间做因果区分。

## 5. 对可解释性实验的决策

暂不做静态权重编辑，也不做单一平均方向的激活替换。下一轮先做任务对级留出预测：

- 按 12 个原始任务对划分训练/留出；
- 特征包括 hidden-state 差向量的低维投影、L2 范数、余弦、位置和格式 baseline margin；
- 目标是逐任务对的 rules-only 相对格式差值；
- 采用 leave-one-pair-out，而不是随机拆排列，防止同一任务的四个排列泄漏到训练和测试两边；
- 使用置换标签检验，控制多层扫描。

如果 Qwen2.5 的规则收益在任务对留出后仍可预测，而 Qwen3/Qwen3.5 不可预测，才有理由寻找模型特异的中间表征。

## 6. 可复核文件

- Qwen3 分析：[round78_qwen3_hard_rules_hidden_analysis.json](outputs/round78_qwen3_hard_rules_hidden_analysis.json)
- Qwen3 关系分析：[round78_qwen3_hard_relation_hidden_analysis.json](outputs/round78_qwen3_hard_relation_hidden_analysis.json)
- Qwen2.5 分析：[round77_qwen25_hard_rules_hidden_analysis.json](outputs/round77_qwen25_hard_rules_hidden_analysis.json)
- Qwen2.5 关系分析：[round77_qwen25_hard_relation_hidden_analysis.json](outputs/round77_qwen25_hard_relation_hidden_analysis.json)
- Qwen3.5 分析：[round72_qwen35_hard_rules_hidden_analysis.json](outputs/round72_qwen35_hard_rules_hidden_analysis.json)
- Qwen3.5 关系分析：[round72_qwen35_hard_relation_hidden_analysis.json](outputs/round72_qwen35_hard_relation_hidden_analysis.json)
- hidden 采集脚本：[round65_rules_hidden.py](../../round65_rules_hidden.py)
- 关系分析脚本：[analyze_round69_relation_hidden.py](../../analyze_round69_relation_hidden.py)
