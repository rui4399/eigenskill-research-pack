# 第 41 轮：独立任务 holdout 与模型 × 任务关系复验

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
精度：BF16；无量化、无训练、无权重修改

## 1. 实验目的

第 40 轮在 120 个原始题对上发现，模型对 `systematic-debugging` 的响应不同，但 Qwen3-0.6B 的正向变化同时出现在 Relevant、Irrelevant 和 Conflicting 任务中，不能直接解释为 Skill 特异能力。

第 41 轮使用全新手写任务族，不从 R36–R40 题目改写：

- 48 个原始题对；
- Relevant、Irrelevant、Conflicting 各 16 个；
- 每个题目生成四种选项排列；
- 三个模型；
- 四个条件：`format-control`、真实 `full`、`rules`、真实 `wrong`。

每个模型得到 192 个排列任务 × 4 个条件 = 768 条记录，三模型共 2304 条。

## 2. 题库审计

R41 题库在第一次生成时少了一条 Relevant 和一条 Irrelevant 任务，脚本的结构断言在模型运行前拦截了这次不平衡。补齐后重新生成并通过审计：

| 指标 | 数值 |
|---|---:|
| 原始题对 | 48 |
| Relevant | 16 |
| Irrelevant | 16 |
| Conflicting | 16 |
| 四排列任务 | 192 |
| 每个排列版本 | 48 |
| 最终 gold A/B/C/D | 48/48/48/48 |

因此本轮没有使用第一次不完整题库运行模型。

## 3. 运行完整性

| 模型 | 最终记录数 | guard | 量化 |
|---|---:|---|---|
| Qwen3-0.6B | 768 | 通过 | 否 |
| Qwen2.5-1.5B-Instruct | 768 | 通过 | 否 |
| Qwen3.5-0.8B | 768 | 通过 | 否 |

`full` 使用本地真实 `systematic-debugging/SKILL.md`；`wrong` 使用本地真实 `verification-before-completion/SKILL.md`。参考文本 hash 与 R39/R40 修正版一致。

## 4. 独立 holdout 结果

准确率先对同一题对的四个选项排列取平均，再在关系类别的 16 个原始题对上取平均。括号内为 `full - format-control` 的配对 bootstrap 95% 区间，bootstrap 单位为原始题对。

| 模型 | Relevant | Irrelevant | Conflicting | 总体 full 差值 |
|---|---:|---:|---:|---:|
| Qwen3-0.6B | +3.1 pp [-4.7, 14.1] | +1.6 pp [-4.7, 7.8] | +1.6 pp [0.0, 4.7] | +2.1 pp [-1.6, 6.8] |
| Qwen2.5-1.5B | −4.7 pp [-12.5, 0.0] | −7.8 pp [-15.6, 0.0] | −10.9 pp [-18.8, −4.7] | −7.8 pp [-12.5, −3.6] |
| Qwen3.5-0.8B | −28.1 pp [-46.9, −10.9] | −4.7 pp [-12.5, 1.6] | −12.5 pp [-29.7, 3.1] | −15.1 pp [-24.5, −6.3] |

## 5. 主要发现

### 5.1 Qwen3-0.6B 的正向效应没有独立复现

R40 中 Qwen3-0.6B 的 Relevant 增益为 +3.3 pp。R41 独立任务中为 +3.1 pp，但区间跨 0；而 Irrelevant 和 Conflicting 也有相近的正向点估计。

因此不能把 Qwen3-0.6B 的变化解释为 Relevant 特异 Skill 增益。这个候选暂时不能进入正向能力电路分析。

### 5.2 Qwen2.5-1.5B 的负向响应部分复现

R40 中 Qwen2.5-1.5B 在 Relevant 任务上为 −9.2 pp；R41 为 −4.7 pp，区间上限为 0。Conflicting 任务的负向变化更稳定，为 −10.9 pp，95% CI 不含 0。

这说明该模型对 Skill 参考文本可能存在稳定的干扰响应，但 Relevant 任务上的独立复现仍不够强。

### 5.3 Qwen3.5-0.8B 出现最清晰的独立 Relevant 退化

Qwen3.5-0.8B 在 R41 Relevant 任务上的 full 差值为：

\[
\Delta_{\mathrm{Relevant}}=-28.1\text{ pp}
\]

95% bootstrap 区间为 [-46.9, -10.9]，排除 0。

同一模型在 Irrelevant 任务上的差值只有 −4.7 pp，区间跨 0。虽然 Conflicting 任务仍有负向点估计，但区间也跨 0。

这一结果首次提供了一个适合进入隐藏状态阶段的行为对象：**在独立任务上，Qwen3.5-0.8B 的完整 systematic-debugging 文本主要造成 Relevant 任务退化。**

这里的“主要”表示效应大小和区间证据，不表示已经证明了内部机制。

## 6. 当前行为门槛判断

| 目标 | 当前状态 |
|---|---|
| 真实 Skill 改变预训练模型行为 | 已观察到 |
| 四排列后仍能观察到模型间差异 | 已观察到 |
| Qwen3-0.6B 的正向 Relevant 增益独立复现 | 未通过 |
| Qwen2.5-1.5B 的 Relevant 负向效应独立复现 | 边界，不充分 |
| Qwen3.5-0.8B 的 Relevant 负向效应独立复现 | 通过初步门槛 |
| Skill 对应稳定固定方向 | 未证明 |
| 可进行权重编辑 | 未通过 |

## 7. 第 42 轮：进入隐藏状态预测

第 42 轮不做权重修改，也不先做平均方向替换。只研究 Qwen3.5-0.8B 的 R41 行为对象：

1. 取 16 个 Relevant 原始题对的四排列任务；
2. 比较 `format-control` 与真实 `full`；
3. 在每个候选层提取题目末端隐藏状态；
4. 定义逐题标签：

   - `full_correct = 1, format_correct = 0`：Skill 修复；
   - `full_correct = 0, format_correct = 1`：Skill 造成退化；
   - 其余：无变化。

5. 用题对分组留出验证预测标签，不把四个排列拆成独立样本；
6. 与 margin、输入长度和选项位置等简单基线比较；
7. 只有当隐藏状态特征在题对留出集上超过这些基线，才进行层内激活替换。

这个顺序可以回答：

> 哪些内部表征能够预测模型会在哪些 Relevant 任务上被完整 Skill 干扰？

它不会预先假设一个 `systematic-debugging` 固定方向，也不会把 R41 的负向行为自动说成 Skill 电路。

## 8. 可复核文件

- [build_round41_tasks.py](../../build_round41_tasks.py)
- [round41_independent_holdout_four_positions.json](outputs/round41_independent_holdout_four_positions.json)
- [round41_qwen3_06.jsonl](outputs/round41_qwen3_06.jsonl)
- [round41_qwen25_15.jsonl](outputs/round41_qwen25_15.jsonl)
- [round41_qwen35_08.jsonl](outputs/round41_qwen35_08.jsonl)
- [round41_holdout_analysis.json](outputs/round41_holdout_analysis.json)
- [analyze_round41.py](../../analyze_round41.py)

