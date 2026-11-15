# 第85轮：三模型 × 24 个全新 Relevant 任务独立复现

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R81 全新构造的 24 个 Relevant 任务对，四个选项排列，共 96 个排列任务/模型  
条件：`format-control`、`rules-only`、`length-control`、`structure-control`、`full`、`wrong`

## 1. 实验目的

第82轮在 24 个新任务对上发现 Qwen2.5 的 rules-only 提升 +16.7 pp。本轮在完全相同的任务池上运行三个模型，检验：

1. Qwen2.5 的收益能否保留；
2. Qwen3 和 Qwen3.5 是否表现为中性对照；
3. 长 Skill 文本的负效应是否仍然是跨模型主效应。

## 2. 总体结果

| 模型 | format | rules-only | 差值 | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5-1.5B | 67.7% | **84.4%** | **+16.7 pp** | 38.5% | 39.6% | 37.5% | 39.6% |
| Qwen3-0.6B | 88.5% | 89.6% | +1.0 pp | 36.5% | 34.4% | 33.3% | 36.5% |
| Qwen3.5-0.8B | 90.6% | 93.8% | +3.1 pp | 38.5% | 39.6% | 35.4% | 39.6% |

三模型中，只有 Qwen2.5 的 rules-only 增益达到明显幅度。Qwen3 和 Qwen3.5 的变化较小，且不需要引入 Skill-specific 解释即可由抽样误差解释。

## 3. 任务对 bootstrap

bootstrap 单位为 24 个原始任务对，重采样 20,000 次。下表为相对于 format-control 的百分点差值和 95% CI。

| 模型 | rules-only | length-control | structure-control | full | wrong |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-1.5B | **+16.7 [+3.1,+31.2]** | −29.2 [−48.9,−9.4] | −28.1 [−45.8,−10.4] | −30.2 [−44.8,−14.6] | −28.1 [−43.8,−11.5] |
| Qwen3-0.6B | +1.0 [−2.1,+4.2] | −52.1 [−63.5,−40.6] | −54.2 [−65.6,−42.7] | −55.2 [−67.7,−42.7] | −52.1 [−63.5,−40.6] |
| Qwen3.5-0.8B | +3.1 [−4.2,+10.4] | −52.1 [−62.5,−42.7] | −51.0 [−61.5,−40.6] | −55.2 [−65.6,−44.8] | −51.0 [−65.6,−35.4] |

## 4. 主要发现

### 4.1 Qwen2.5 的短规则收益通过了独立任务复现

Qwen2.5 在 R71 的 12 个难任务对上为 +8.3 pp，在 R81 的 24 个全新任务对上为 +16.7 pp。两批任务方向一致，且 R81 的任务对 bootstrap 区间不跨 0。

这使 Qwen2.5 × `systematic-debugging` 短规则成为当前最值得进入机制分析的行为候选。

准确的表述是：

> 在两批受控的 Relevant 任务上，Qwen2.5-1.5B 对短 debugging 规则摘要表现出可复现的正向行为响应。

不能把它写成对所有任务的普遍能力提升。

### 4.2 对照模型没有出现同等幅度收益

同一 R81 任务池上，Qwen3 只有 +1.0 pp，Qwen3.5 为 +3.1 pp。这排除了“所有模型都因任务重写而普遍受益”的简单解释，并形成了模型 × 短规则交互候选。

### 4.3 长 Skill 负效应仍然是跨模型主效应

三个模型中，`length-control`、`structure-control`、`full`、`wrong` 都明显低于格式控制。Qwen2.5 的 rules-only 收益与完整 Skill 文档的负效应同时存在，说明短规则摘要和原始长文档必须作为不同干预量研究。

## 5. 仍然缺少的证据

当前还没有证明：

1. Qwen2.5 的收益来自某个固定内部方向；
2. hidden state 能在独立任务上预测收益；
3. 多 token activation patch 能改变对应行为；
4. 修改权重能够保留收益并避免其他能力退化；
5. 规则摘要在外部自然任务上同样有效。

R79–R80 中同一候选的 hidden-state 简单余弦和任务对 LOO 预测没有通过多层置换校正，因此下一阶段不能直接从旧 hidden 结果推导机制。

## 6. 下一步机制门槛

现在可以正式进入 Qwen2.5 候选机制分析，但采用严格门槛：

1. 对 R81 三模型采集 `format-control`、`rules-only`、`structure-control` hidden state；
2. 按 24 个任务对做留出预测；
3. 用 Qwen3/Qwen3.5 作为负向模型对照；
4. 比较规则条件下的逐题修复矩阵，而不是只比较总正确率；
5. 只有 Qwen2.5 的内部特征在独立任务上超过 baseline margin，并且通过置换校正，才做 activation patch；
6. 即使 activation patch 成功，也要用随机 span、位置匹配 span 和等幅度方向作为控制。

## 7. 当前论文主结果候选

目前最有价值的论文逻辑是：

\[
\text{真实 Skill 文档}
\rightarrow
\text{长上下文干扰}
\]

与

\[
\text{短可执行规则}
\times
\text{模型}
\rightarrow
\text{模型特异的行为适配}
\]

这两条效应已经在行为层面被部分分离。下一步的任务是判断第二条是否存在可验证的内部表征，而不是继续把第一条的长文档状态差异当作技能机制。

## 8. 可复核文件

- 任务：[round81_unseen_relevant_four_positions.json](outputs/round81_unseen_relevant_four_positions.json)
- Qwen2.5：[round81_qwen25_unseen_behavior.jsonl](outputs/round81_qwen25_unseen_behavior.jsonl)
- Qwen3：[round83_qwen3_unseen_behavior.jsonl](outputs/round83_qwen3_unseen_behavior.jsonl)
- Qwen3.5：[round84_qwen35_unseen_behavior.jsonl](outputs/round84_qwen35_unseen_behavior.jsonl)
- 三模型 bootstrap：[round84_three_model_unseen_bootstrap.json](outputs/round84_three_model_unseen_bootstrap.json)
- 任务生成脚本：[build_round81_unseen_relevant.py](../../build_round81_unseen_relevant.py)
- 行为脚本：[run_round63_structure_control.py](../../run_round63_structure_control.py)
