# 第59轮：R48 未见任务的三模型行为关系复验

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
精度：BF16；无量化、无训练、无权重修改

## 1. 实验目的

R56 在 R41 独立任务上发现 Qwen3.5-0.8B 的 Relevant 与 Irrelevant 交互方向不同。R59 使用此前用于隐藏状态留出的 R48 新任务池，统一运行三模型的行为评分，检验这一模型 × 任务关系模式能否跨任务保留。

## 2. 实验规模

- Relevant、Irrelevant、Conflicting 各 8 个原始任务；
- 每个原始任务四个选项排列，共 96 个排列任务；
- 三种条件：`format-control`、真实 `systematic-debugging`、真实 `verification-before-completion`；
- 每个模型 288 条条件记录，三模型共 864 条；
- 通过 GPU guard；三个模型均无量化。

每个选项使用逐项 log-prob 平均分，避免 Qwen3.5-0.8B 四选项 batch 造成显存峰值。第一次批量评分在 7753/8151 MiB 时被 guard 拦截，未产生数据；修正后正式运行的峰值显存均低于 guard 上限。

## 3. 分层正确率

| 模型 | 关系 | format-control | full | wrong |
|---|---|---:|---:|---:|
| Qwen3-0.6B | Relevant | 81.3% | 31.3% | 31.3% |
| Qwen3-0.6B | Irrelevant | 78.1% | 25.0% | 21.9% |
| Qwen3-0.6B | Conflicting | 78.1% | 40.6% | 50.0% |
| Qwen2.5-1.5B | Relevant | 81.3% | 37.5% | 37.5% |
| Qwen2.5-1.5B | Irrelevant | 90.6% | 25.0% | 21.9% |
| Qwen2.5-1.5B | Conflicting | 90.6% | 40.6% | 50.0% |
| Qwen3.5-0.8B | Relevant | 96.9% | 34.4% | 37.5% |
| Qwen3.5-0.8B | Irrelevant | 93.8% | 12.5% | 18.8% |
| Qwen3.5-0.8B | Conflicting | 93.8% | 43.8% | 37.5% |

R48 任务池中，完整 Skill 使三个模型在所有关系上都明显下降。错误 Skill 也造成相近幅度的下降，说明这里的主效应可能包含长参考文本、提示竞争和任务构造带来的干扰。

## 4. 模型 × 关系交互残差

以原始题对为 bootstrap 单位，先计算四个位置的 `full - format-control`，再去除模型和关系主效应：

| 模型 | Relevant | Irrelevant | Conflicting |
|---|---:|---:|---:|
| Qwen3-0.6B | −5.9 pp [−20.8, +9.4] | +5.6 pp [−8.7, +19.1] | +0.3 pp [−14.9, +17.0] |
| Qwen2.5-1.5B | +6.6 pp [−8.3, +22.6] | −0.7 pp [−13.5, +12.5] | −5.9 pp [−21.5, +9.0] |
| Qwen3.5-0.8B | −0.7 pp [−14.9, +13.2] | −4.9 pp [−17.7, +8.7] | +5.6 pp [−9.4, +20.5] |

所有交互残差的 95% 区间都跨 0。R59 没有复现 R41 中 Qwen3.5-0.8B 的 Relevant 负交互残差和 Irrelevant 正交互残差。

## 5. 当前判断

R59 将目前的证据拆成两个层次：

1. **Skill 文本的行为主效应可复现**：在新的 R48 任务池中，完整真实 Skill 对三个模型都造成明显行为改变，且多数为下降。
2. **模型 × 任务关系的特异交互不稳定**：R41 中的 Qwen3.5-0.8B 关系模式没有在 R48 中保留。

因此，R41 的交互对象还不能进入最终因果机制论证。继续在它上面做激活替换会有重复利用开发集的风险。

R59 还显示，`correct - wrong` 不能自动解释为 Skill 能力增益，因为 wrong Skill 在新任务池中同样会强烈改变结果。完整 Skill、错误 Skill 和长参考文本的干扰必须继续拆分。

## 6. 下一步

下一轮不直接做激活替换，先做一个长度与格式严格匹配的行为控制：

- `format-control`：无 Skill 内容；
- `length-control`：随机或中性文本，匹配完整 Skill 的 token 长度和段落结构；
- `rules-only`：只保留可执行规则；
- `full`：完整真实 Skill；
- `wrong`：另一个真实 Skill。

在 R48 新任务池和三模型上比较这些条件。如果 `full` 与 `rules-only` 都明显区别于 length-control，才可以把变化归因到 Skill 规则；如果它们与 length-control 相近，论文应把主要结论写成“长参考文本对预训练模型产生强干扰，具体 Skill 机制未被分离”。

## 7. 可复核文件

- Qwen3-0.6B：[round59_qwen3_behavior.jsonl](outputs/round59_qwen3_behavior.jsonl)
- Qwen2.5-1.5B：[round59_qwen25_behavior.jsonl](outputs/round59_qwen25_behavior.jsonl)
- Qwen3.5-0.8B：[round59_qwen35_behavior.jsonl](outputs/round59_qwen35_behavior.jsonl)
- GPU guard：[round59_qwen3_behavior_guard.json](outputs/round59_qwen3_behavior_guard.json)、[round59_qwen25_behavior_guard.json](outputs/round59_qwen25_behavior_guard.json)、[round59_qwen35_behavior_guard.json](outputs/round59_qwen35_behavior_guard.json)
- 交互分析：[round59_relation_interaction_bootstrap.json](outputs/round59_relation_interaction_bootstrap.json)
- 行为脚本：[run_round59_behavior.py](../run_round59_behavior.py)
