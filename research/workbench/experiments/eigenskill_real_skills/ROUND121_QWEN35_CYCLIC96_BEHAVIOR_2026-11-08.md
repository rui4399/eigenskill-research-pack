# ROUND121：Qwen3.5 96 题循环标签校准行为结果

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：ROUND81 全部 96 道 Relevant 任务，4 个答案位置  
阶段：当前只校准阶段 1 的行为选择

## 1. 协议

每道题使用四个循环标签排列：`ABCD`、`BCDA`、`CDAB`、`DABC`。每个语义选项恰好出现在 A/B/C/D 一次。四个标签候选采用 batch=2 前向，得到标签分数后映射回语义选项并取平均。

这一步解决了直接字母评分中的标签位置先验，同时保持原始任务、Skill 文本和模型不变。

## 2. 全量结果

| 条件 | 聚合正确数 | 聚合准确率 | 24 个任务对 bootstrap 95% CI |
|---|---:|---:|---:|
| Format-control | 75/96 | 78.1% | [66.7%, 88.5%] |
| Full Skill | 90/96 | 93.8% | [86.5%, 99.0%] |
| Wrong Skill | 93/96 | 96.9% | [91.7%, 100%] |

未聚合的逐排列字母预测分别为 133/384、288/384、308/384。这个数值受到标签先验影响，不作为最终行为指标。

## 3. 聚合标签分布

| 条件 | A | B | C | D |
|---|---:|---:|---:|---:|
| Format-control | 45 | 20 | 17 | 14 |
| Full Skill | 25 | 24 | 26 | 21 |
| Wrong Skill | 25 | 24 | 25 | 22 |

Full 和 Wrong 的聚合预测接近均衡，Format 仍有 A 偏多，但已经不再是原来 24/24 的单标签退化。循环排列至少消除了最强的一阶标签偏置。

## 4. 研究解释

Qwen3.5 在这组阶段 1 过程任务上，Full Skill 相对 Format-control 提升 15.6 个百分点；但是 Wrong Skill 相对 Format-control 提升 18.8 个百分点，并且 Wrong 比 Full 高 3.1 个百分点。

因此，本轮不能支持“正确 systematic-debugging 规则特异性增强调试过程”的结论。更合理的解释仍可能包括：

- 参考文本长度和结构改变了模型的注意力分布；
- Wrong Skill 也包含了完成检查、证据和行动等通用工作结构；
- 阶段 1 任务本身更容易从任意结构化参考文本中受益；
- 位置校准改善了测量，但没有解决 Skill 内容的因果归因。

## 5. 下一步

用完全相同的循环标签校准协议运行 Qwen3-0.6B 与 Qwen2.5-1.5B。重点比较：

1. Full-Format 是否在三个模型都为正；
2. Wrong-Format 是否同样为正；
3. Full-Wrong 是否在任一模型上稳定为正；
4. 只有 Full 相对 Format 为正、且 Full 相对 Wrong 也为正时，才进入阶段 2/3 和隐藏状态分析。

原始数据：`outputs/round120_qwen35_cyclic96.json`  
Guard 数据：`outputs/round120_qwen35_cyclic96_guard.json`  
校准脚本：`sources/round117_permutation_calibration.py`
