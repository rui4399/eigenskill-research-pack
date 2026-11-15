# ROUND93：未见任务对的隐藏状态留一预测

日期：2026-11-08  
数据：ROUND81 的 24 个全新 Relevant 任务对，共 96 道任务、4 个答案位置。  
目标：检验隐藏状态特征能否在任务对留出条件下预测 `rules-only` 相对 `format-control` 的逐题收益。

## 1. 预测定义

对每个任务定义行为目标：

\[
\Delta_i = \mathrm{correct}_{rules,i}-\mathrm{correct}_{format,i}
\]

按任务对聚合后，用每一层的以下特征进行 ridge 留一预测：

- `rules-only` 与 `format-control` 的余弦相似度；
- 两者 hidden state 差分范数；
- format 条件的答案 margin；
- rules 条件的答案 margin。

每次留出一个任务对，标准化参数只由其余任务对计算。层数从第 1 层到第 24 层搜索，并用 5000 次任务对标签置换计算“跨层最大绝对相关”的校正 p 值。

## 2. 结果

| 模型 | 任务对 | 跨层最大绝对相关 | 最大层置换 p 值 |
|---|---:|---:|---:|
| Qwen2.5-1.5B | 24 | 0.183 | 0.966 |
| Qwen3-0.6B | 24 | 0.332 | 0.814 |
| Qwen3.5-0.8B | 24 | 0.565 | 0.409 |

Qwen3.5 的未经校正相关最高，但它是在 24 层中取最大值后仍未超过置换分布。Qwen2.5 是行为收益最稳定的模型，但其隐藏特征没有形成可留出的预测信号。

在最大 `all_features` 相关对应的层上，隐藏差分与 baseline margin 的相关也不稳定：

| 模型 | 最大 all-features 层 | hidden-only 相关 | baseline margin 相关 |
|---|---:|---:|---:|
| Qwen2.5-1.5B | 13 | −0.546 | +0.139 |
| Qwen3-0.6B | 7 | −0.784 | −0.193 |
| Qwen3.5-0.8B | 3 | −0.818 | −0.307 |

这些层内相关不能单独解释为机制，因为层是通过同一批数据搜索的，且与置换校正后的整体结果不一致。

## 3. 研究判断

本轮不支持以下推断：

1. `rules−format` 的静态 hidden difference 能预测哪些任务会受益；
2. Qwen2.5 的重复行为收益已经对应到可分离的内部方向；
3. 可以依据当前余弦或范数直接进行大幅激活替换；
4. 通过挑选相关最高的层就能得到稳定因果机制。

结合 ROUND89，本阶段的证据结构是：

- 行为层：Qwen2.5 × 短 `systematic-debugging` 规则在两批独立任务对上重复出现正向收益；
- 表征层：三个模型均出现规则与格式状态高度相似；
- 预测层：隐藏特征无法在任务对留出条件下稳定预测逐题收益；
- 因果层：尚未有激活替换证据。

因此，目前最合理的解释仍然是：规则收益可能依赖模型在特定输入上的非线性决策边界、答案 margin 或 token 级局部计算，而不是一个可以由全局 pooled hidden state 表示的固定 Skill 方向。

## 4. 下一步的最小因果实验

虽然预测门槛没有通过，但为了判断“没有预测信号”究竟是特征提取过粗，还是没有可干预方向，可以做一次严格受限的探索性干预：

1. 只用 Qwen2.5；
2. 只选 2～3 个预先指定层，不按干预结果挑层；
3. 在最终答案位置使用 `rules−format` 差分；
4. 设定极小幅度和固定相对范数；
5. 与等范数随机方向、`structure−format` 方向同时比较；
6. 目标任务、无关任务和基础能力都要记录；
7. 结果只作为机制筛选，不作为成功的 Skill 编辑结论。

如果规则差分与随机方向没有选择性差异，就停止激活编辑，转向 token-level / step-level 表征；如果出现选择性差异，再增加独立任务复验后才能讨论因果性。

## 5. 可复核文件

- Qwen2.5 留一结果：[round90_qwen25_unseen_pair_loo.json](outputs/round90_qwen25_unseen_pair_loo.json)
- Qwen3 留一结果：[round91_qwen3_unseen_pair_loo.json](outputs/round91_qwen3_unseen_pair_loo.json)
- Qwen3.5 留一结果：[round92_qwen35_unseen_pair_loo.json](outputs/round92_qwen35_unseen_pair_loo.json)
- 三模型隐藏状态报告：[ROUND89_THREE_MODEL_UNSEEN_HIDDEN_COMPARISON_2026-11-08.md](ROUND89_THREE_MODEL_UNSEEN_HIDDEN_COMPARISON_2026-11-08.md)
