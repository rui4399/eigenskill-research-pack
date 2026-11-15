# 第二十四轮：隐藏状态位置控制（Qwen3-0.6B）

本轮在 V23 的 48 道诊断任务上记录 format-control、unknown-only 和 non-unknown-only 三个条件的隐藏状态。对每道题保存问题末尾、四个选项末尾以及整个序列末尾的表示，层位为 7、14、21、28。共 144 条条件记录，全部 BF16、无量化。

## 留一题族 AUC

| 规则 | question 末尾 | option A | option B | option C | option D | sequence 末尾 |
|---|---:|---:|---:|---:|---:|---:|
| unknown-only | .206 | .313 | .444 | .377 | .361 | .393 |
| non-unknown-only | .800 | .578 | .384 | .212 | .034 | .388 |

特征为各层规则条件与 format-control 的差分范数和余弦相似度，评估仍按基础题族留出。

## 结论

`non-unknown-only` 的信号主要出现在问题文本末尾位置，AUC 为 .800；四个选项末尾的位置效果不一致，整体序列末尾只有 .388。这说明上一轮的 .813 并不是简单的最后 token 格式效应，规则相关信息更可能在模型完成问题语义编码后、进入选项选择前出现。

`unknown-only` 在所有位置都没有超过随机水平，继续支持它没有稳定跨任务隐藏预测特征。

位置控制仍未构成因果证据。问题末尾位置的 AUC 可能包含问题语义差异，因此下一步需要做 activation patching，并设置同题同位置的随机方向和反向替换。

## 下一步

候选层优先选择第 14 层和第 21 层：它们在前两轮的 non-unknown-only 差分中较稳定，同时问题末尾位置在本轮仍有预测力。先做小规模 patching：每类 12 题，比较 operations 与 uncertainty 的行为变化、margin 变化和随机等范数对照。

## 原始文件

- [位置控制脚本](../../diagnostic_position_probe.py)
- [V23 任务](../../project_tracker_v23_diagnostic_tasks.json)
- [逐题结果](./outputs/diagnostic_v23_positions_qwen3_06.jsonl)
- [位置隐藏状态](./outputs/diagnostic_v23_positions_qwen3_06.positions.hidden.pt)
- [GPU guard](./outputs/diagnostic_v23_positions_qwen3_06_guard.json)
