# 第 40 轮：120 题对、四排列与任务关系分层复验

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
精度：BF16；无量化、无训练、无权重修改

## 1. 实验目的

第 39 轮只有 33 个原始题对，已经观察到完整 `systematic-debugging` 在不同模型上方向不同，但无法判断这种差异是否只由少数探针题造成。第 40 轮使用本地冻结的 120 条外部化任务，覆盖 40 个任务族和 4 类场景，每个原始任务生成 4 个选项位置排列。

四类关系为：

| 原始场景 | 本轮标签 | 原始题对数 |
|---|---|---:|
| `applicable` | Relevant | 30 |
| `inapplicable` | Irrelevant | 30 |
| `dual` | Relevant-Dual | 30 |
| `conflict` | Conflicting | 30 |

每个模型使用 480 个排列版本和 8 个条件，共 3840 条逐题记录。三模型总计 11520 条最终记录。每个选项的逐项分数、预测、正确性和 margin 均被保存。

## 2. 运行完整性

| 模型 | 任务排列数 | 条件数 | 最终记录数 | guard | 量化 |
|---|---:|---:|---:|---|---|
| Qwen3-0.6B | 480 | 8 | 3840 | 通过 | 否 |
| Qwen2.5-1.5B-Instruct | 480 | 8 | 3840 | 通过 | 否 |
| Qwen3.5-0.8B | 480 | 8 | 3840 | 通过 | 否 |

本轮使用的参考文本 hash 与 R39 修正版一致：`full` 是真实本地 `systematic-debugging/SKILL.md`，`wrong` 是真实本地 `verification-before-completion/SKILL.md`，`rules`、`format-matched`、`paraphrase` 和 `placebo` 分别使用对应控制文本。

分析按原始题对聚合四个排列，不把排列复制当成独立任务。关系标签由冻结题库按 `pair_id` 恢复，因为复用 runner 没有把 `relation` 字段透传到 JSONL；该问题只影响分析字段，不影响模型推理结果。分析器已按题库映射修复并重新运行。

## 3. 总体准确率与 full 差值

准确率先在四个位置排列上对同一题对取平均，再在 120 个原始题对上平均。括号内为 `full - format-control` 的差值和题对 bootstrap 95% 区间。

| 模型 | None | Format-control | Full | Rules | Format-matched | Paraphrase | Wrong | Placebo |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 30.2% | 30.4% | 34.0%（+3.5 pp；[0.6, 6.7]） | 32.7% | 31.9% | 34.0% | 32.3% | 34.4% |
| Qwen2.5-1.5B | 41.7% | 42.3% | 34.6%（−7.7 pp；[-11.9, -3.5]） | 40.4% | 41.9% | 41.3% | 37.7% | 37.3% |
| Qwen3.5-0.8B | 38.8% | 39.6% | 36.3%（−3.3 pp；[-7.5, 0.4]） | 39.6% | 36.9% | 39.0% | 35.2% | 36.9% |

### 总体解释

扩大到 120 个原始题对后，模型间异质性仍然存在：Qwen3-0.6B 对完整 Skill 有小幅正向变化，Qwen2.5-1.5B 明显负向，Qwen3.5-0.8B 方向为负但区间跨 0。

这比 R39 的 33 题结果更稳定地支持“模型响应不同”，但仍不能支持“Skill 在 Relevant 任务上普遍提升能力”。总体结果混合了四种任务关系，因此必须继续看分层结果。

## 4. 按任务关系分层

下表只报告完整 Skill 相对 `format-control` 的差值。bootstrap 单位是每一类中的 30 个原始题对。

| 模型 | Relevant | Irrelevant | Relevant-Dual | Conflicting |
|---|---:|---:|---:|---:|
| Qwen3-0.6B | +3.3 pp [0.8, 6.7] | +5.8 pp [-0.8, 12.5] | −2.5 pp [-9.2, 3.3] | +7.5 pp [1.7, 14.2] |
| Qwen2.5-1.5B | −9.2 pp [-15.8, -2.5] | −18.3 pp [-29.2, -9.2] | +2.5 pp [-2.5, 7.5] | −5.8 pp [-14.2, 2.5] |
| Qwen3.5-0.8B | −9.2 pp [-16.7, -3.3] | −1.7 pp [-12.5, 7.5] | +0.8 pp [-2.5, 4.2] | −3.3 pp [-13.3, 6.7] |

### 重要观察

1. Qwen3-0.6B 的 full 正向变化不是 Relevant 专属。它在 Conflicting 任务上的增益最大，在 Irrelevant 任务上也有正向点估计，因此目前更像广义上下文响应或答题策略改变。
2. Qwen2.5-1.5B 在 Relevant 和 Irrelevant 任务上都明显下降，说明它的负向变化不能简单解释为无法利用适用 Skill；可能是长参考文本干扰，也可能是该模型对这类提示结构的处理方式不同。
3. Qwen3.5-0.8B 在 Relevant 任务上负向变化明显，但 Relevant-Dual 接近 0，说明任务结构会影响模型响应；这个差异还需要独立任务复验。
4. 三个模型没有出现同一关系类别上的稳定同向正收益。因此当前没有通过“Skill 内容在适用任务上跨模型复用”的行为门槛。

## 5. 位置校正结果

四个排列之间的准确率 spread：

| 模型 | Full | Rules | Format-matched | Wrong | Placebo |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 5.0 pp | 5.8 pp | 6.7 pp | 3.3 pp | 3.3 pp |
| Qwen2.5-1.5B | 4.2 pp | 4.2 pp | 4.2 pp | 3.3 pp | 6.7 pp |
| Qwen3.5-0.8B | 4.2 pp | 2.5 pp | 3.3 pp | 5.8 pp | 3.3 pp |

位置偏置相比 R39 的 6.1–21.2 pp 已明显降低，原因是本轮 120 题平均后位置影响更稳定。但它仍然达到数个百分点，保留四排列仍是必要的协议要求。

## 6. 这一轮支持与不支持的结论

### 支持

- 真实 Skill 文本对三个预训练 Transformer 的行为影响，在更大任务集合上仍然存在；
- 模型之间对同一 Skill 的方向和幅度不同；
- 任务关系会调节这种影响，Relevant、Irrelevant 和 Conflicting 不能合并成一个总准确率；
- 位置排列和控制文本仍然会影响测量结果，必须同时报告。

### 不支持

- 不能声称 `systematic-debugging` 在 Relevant 任务上具有跨模型稳定增益；
- 不能把 Qwen3-0.6B 的正向结果解释成 Skill 特异能力，因为它在 Irrelevant 和 Conflicting 任务上也正向；
- 不能从 R40 推出共享隐藏方向或因果功能电路；
- 不能进入权重修改阶段。

## 7. 对下一轮的决定

R40 已经把行为候选压缩到两个问题：

1. Qwen3-0.6B 的正向变化是否只是研究题库或参考长度效应？
2. Qwen2.5-1.5B / Qwen3.5-0.8B 的负向变化是否能在完全独立的 Relevant 任务上复现？

第 41 轮应使用新的任务族，不再从 R36 任务改写。建议设置 48 个独立题对：Relevant、Irrelevant、Conflicting 各 16 个，继续四排列、四个核心条件（format-control、full、rules、wrong），先把三模型的关系交互做独立复验。若至少一个模型的 full 效应在 Relevant 任务上复现、并在 Irrelevant/Conflicting 中显著不同，才开始提取该模型的逐题隐藏状态特征。

隐藏状态阶段的目标应是预测逐题变化：

\[
P(\text{correct}_{full}-\text{correct}_{format}>0\mid h_l)
\]

而不是继续寻找一个平均 Skill 向量。只有行为层交互通过独立任务复验后，才进行层级扫描、留出预测和激活替换。

## 8. 可复核文件

- [build_round40_tasks.py](../../build_round40_tasks.py)
- [round40_all_tasks_four_positions.json](outputs/round40_all_tasks_four_positions.json)
- [round40_qwen3_06.jsonl](outputs/round40_qwen3_06.jsonl)
- [round40_qwen25_15.jsonl](outputs/round40_qwen25_15.jsonl)
- [round40_qwen35_08.jsonl](outputs/round40_qwen35_08.jsonl)
- [round40_relation_analysis.json](outputs/round40_relation_analysis.json)
- [analyze_round40.py](../../analyze_round40.py)

