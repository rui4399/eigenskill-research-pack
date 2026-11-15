# 第二十二轮：逐题隐藏状态诊断（Qwen3-0.6B）

本轮在第二十一轮 48 道规则诊断题上提取真实预训练 Qwen3-0.6B 的 BF16 隐藏状态。条件包括 format-control、unknown-only、non-unknown-only、format-only 和 wrong，共 240 条记录。每道题保存第 7、14、21、28 层最后位置隐藏向量、选项 log-prob、预测、正确性和 margin。

## 行为标签

对每个规则版本定义逐题改善标签：

`improved = correct(rule) > correct(format-control)`

unknown-only 有 8/48 道题改善，non-unknown-only 有 12/48 道题改善。没有出现规则条件相对 format-control 的逐题退化。

## 隐藏状态预测

特征使用各层 `h_rule - h_format-control` 的范数、余弦相似度和两个条件的隐藏向量范数。评估使用 24 个基础题族留一族出，两个选项位置变体不会同时泄漏到训练和测试。

| 规则版本 | 隐藏特征 LOFO AUC | 隐藏特征准确率 | margin + 类别基线 AUC |
|---|---:|---:|---:|
| unknown-only | .450 | .667 | .950 |
| non-unknown-only | .778 | .750 | .704 |

## 结果解释

当前隐藏状态结果是混合的。对于 unknown-only，隐藏差分没有超过简单的行为 margin 和任务类别基线；第 14 层的差分范数与改善标签相关，但留出 AUC 只有 .450。此时不能声称已经找到“不臆造未知信息”的内部表征。

对于 non-unknown-only，隐藏特征 LOFO AUC 为 .778，高于 margin + 类别基线的 .704，说明操作规则可能在中间和后段层留下了能预测逐题改善的状态差异。但样本只有 48 题，且特征仍然是最后位置向量的简单统计，结果需要独立任务复现。

这轮还说明“行为 margin”必须作为强基线：如果隐藏特征不能超过它，就不能把稳定隐藏状态差异解释为规则机制。下一步应在新的诊断任务上复制 non-unknown-only 的预测结果，并提取更有语义对应性的阶段位置，而不是只使用序列最后位置。

## 下一步

1. 构造第二套规则诊断任务，保持 uncertainty / operations 两类，但更换全部题目。
2. 在 Qwen3-0.6B 上复现 non-unknown-only 的 hidden AUC，并加入 permutation test。
3. 记录问题末尾、选项末尾和每个选项自身的 hidden state，比较最后位置是否只是格式位置效应。
4. 若跨任务仍超过 margin 基线，再做 activation patching：将操作规则条件的中间层向量替换到 format-control，设置等范数随机替换对照。

## 原始文件

- [隐藏状态提取脚本](../../diagnostic_hidden_probe.py)
- [诊断任务](../../project_tracker_v21_diagnostic_tasks.json)
- [逐题结果](./outputs/diagnostic_hidden_qwen3_06.jsonl)
- [隐藏状态张量](./outputs/diagnostic_hidden_qwen3_06.hidden.pt)
- [聚合分析](./outputs/diagnostic_hidden_analysis.json)
- [GPU guard](./outputs/diagnostic_hidden_qwen3_06_guard.json)
