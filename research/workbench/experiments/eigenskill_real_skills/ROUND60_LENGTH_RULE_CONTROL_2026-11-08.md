# 第60轮：完整 Skill、核心规则与等长文本控制

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务池：R48 新任务，Relevant、Irrelevant、Conflicting 各 8 个原始任务，四排列

## 1. 实验目的

R59 发现完整 Skill 在 R48 新任务上对三个模型都造成大幅下降，但错误 Skill 也有类似影响，因此不能把 `full - format-control` 直接解释为 Skill 规则效应。本轮增加两个控制：

- `length-control`：中性文本，匹配完整 Skill 的 token 长度；
- `rules-only`：从真实 `systematic-debugging/SKILL.md` 中提取核心可执行规则。

## 2. 实验规模

- 96 个排列任务；
- 5 个条件；
- 共 480 条条件记录；
- 逐选项 log-prob 平均分；
- GPU guard 通过，峰值显存约 4607 MiB / 8151 MiB。

## 3. 总体结果

| 条件 | 正确率 | 相对 format-control |
|---|---:|---:|
| format-control | **95.0%** | — |
| rules-only | 94.0% | −1.0 pp |
| length-control | 33.0% | −62.0 pp |
| full | 30.0% | −65.0 pp |
| wrong | 31.0% | −64.0 pp |

## 4. 关系分层结果

| 关系 | format-control | rules-only | length-control | full | wrong |
|---|---:|---:|---:|---:|---:|
| Relevant | 96.9% | 96.9% | 34.4% | 34.4% | 37.5% |
| Irrelevant | 93.8% | 87.5% | 18.8% | 12.5% | 18.8% |
| Conflicting | 93.8% | 96.9% | 46.9% | 43.8% | 37.5% |

核心规则摘要几乎保持了 format-control 的正确率，而等长中性文本已经造成与完整 Skill 相近的下降。完整 Skill 和错误 Skill 的强干扰也相近。

## 5. 主要判断

这轮是当前研究中最重要的控制结果之一：在 R48 任务池和 Qwen3.5-0.8B 上，完整 Skill 的行为下降主要由长参考上下文造成，不能直接归因于 `systematic-debugging` 的具体规则。

同时，`rules-only` 几乎保持基线，说明至少在这套任务上，短而直接的规则摘要没有造成同样的上下文干扰。它还没有证明规则摘要提升了能力，因为 baseline 已经很高；它证明的是“保留规则”和“保留原始长文档”产生了非常不同的行为后果。

这个结果也解释了此前若干轮的矛盾现象：

- 完整 Skill 的行为影响可以很强；
- hidden state 差异可以稳定存在；
- 但固定 Skill 方向和静态过程 span 干预没有稳定因果效应；
- 因为强行为变化可能主要来自上下文容量、注意力竞争和格式/长度干扰。

## 6. 局限

`length-control` 使用了中性重复文本，虽然 token 长度匹配完整 Skill，但语义、标点分布和段落结构还没有完全匹配。`rules-only` 是人工抽取的摘要，也没有做到词数和结构等同。因此，本轮已经排除了“只要存在规则文本就必然产生下降”，但还需要在另外两个模型上复现，并增加语义保持改写控制。

## 7. 下一步

用完全相同的 R48 任务池和五条件迁移到 Qwen3-0.6B、Qwen2.5-1.5B：

1. 检查 `rules-only` 是否跨模型保持接近 baseline；
2. 检查 `length-control` 是否在三个模型上都产生强干扰；
3. 计算模型 × 条件 × 任务关系的交互；
4. 只有规则摘要能够稳定保留行为、且等长控制能够解释完整 Skill 的大部分变化，才进入下一阶段的规则条件化隐藏状态分析。

## 8. 可复核文件

- 结果：[round60_qwen35_control.jsonl](outputs/round60_qwen35_control.jsonl)
- 元数据：[round60_qwen35_control.meta.json](outputs/round60_qwen35_control.meta.json)
- GPU guard：[round60_qwen35_control_guard.json](outputs/round60_qwen35_control_guard.json)
- 运行脚本：[run_round59_behavior.py](../run_round59_behavior.py)
- R59 对照：[ROUND59_UNSEEN_BEHAVIOR_RELATION_REPLICATION_2026-11-08.md](ROUND59_UNSEEN_BEHAVIOR_RELATION_REPLICATION_2026-11-08.md)
