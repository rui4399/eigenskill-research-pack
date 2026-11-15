# 第80轮：任务对级 LOO hidden-state 预测与置换校正

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R71 的 12 个难 Relevant 原始任务对，每对 4 个排列  
目标：预测 `rules-only` 相对 `format-control` 的任务对级正确性差值

## 1. 为什么使用任务对级 LOO

四个选项排列共享同一个任务内容。如果随机拆分排列，训练和测试会共享同一任务，导致信息泄漏。因此本轮把四个排列先聚合为一个任务对，并使用 12 个任务对做 leave-one-pair-out 预测。

预测目标为：

\[
\Delta y_p = \overline{y_p(\mathrm{rules\text{-}only})}
- \overline{y_p(\mathrm{format})}
\]

特征包括：

- 每个候选层的 rules/format hidden 余弦；
- rules/format hidden 差向量的 L2 范数；
- format baseline margin；
- rules-only margin。

使用 ridge LOO。层级扫描从第1层至第24层，并对每次置换取所有层的最大绝对相关，控制多层搜索。

## 2. 结果

| 模型 | 最大绝对 LOO 相关 | 最大相关出现层 | 置换校正 p |
|---|---:|---:|---:|
| Qwen3-0.6B | 0.427 | 第10层 | 0.827 |
| Qwen2.5-1.5B | 0.327 | 第11层 | 0.649 |
| Qwen3.5-0.8B | 0.748 | 第9层 | 0.130 |

三个模型均未达到多层扫描后的可靠预测阈值。Qwen3.5 的未校正相关看起来较高，但在 5000 次任务对标签置换后仍有较高概率出现同等大小的最大相关。

## 3. hidden 特征与 baseline margin 的比较

最强层的 LOO 相关拆解如下：

| 模型 | all features | baseline margin | hidden-only |
|---|---:|---:|---:|
| Qwen3-0.6B，第10层 | −0.43 | −0.62 | −0.41 |
| Qwen2.5-1.5B，第11层 | +0.33 | −0.03 | +0.12 |
| Qwen3.5-0.8B，第9层 | −0.75 | −0.78 | −0.58 |

Qwen3 和 Qwen3.5 中，较强的预测关系主要已经存在于格式条件的 baseline margin。加入 hidden 特征没有超过这个基线。Qwen2.5 中 baseline margin 相关接近 0，hidden-only 有轻微相关，但加入所有特征后的最大相关仍未通过置换检验。

## 4. 当前能得到的结论

### 已经得到

1. R76 的 Qwen2.5 +8.3 pp 候选没有在 12 个任务对上形成可靠的 hidden-state 留出预测。
2. 规则状态与格式状态的简单余弦不能作为跨模型行为收益的通用预测指标。
3. 观察到的部分相关可以由 baseline margin 和任务难度解释。
4. 任务对级聚合和置换最大值校正显著降低了单层扫描产生的假阳性风险。

### 尚未得到

- 没有得到可复现的 Skill-specific hidden feature；
- 没有得到跨模型统一层；
- 没有得到对独立任务的因果行为预测；
- 没有条件进入静态权重编辑。

## 5. 对论文逻辑的影响

当前证据支持的论文主线已经从“找到一个 Skill 方向并编辑权重”收敛为：

1. 真实 Skill 文本确实改变模型输出；
2. 完整长 Skill 的主要行为效应由长度和结构干扰解释；
3. 短规则摘要在不同模型上产生不同的行为响应；
4. 这种模型 × 规则交互候选不能由简单 hidden-state 余弦、固定层或静态方向解释；
5. 行为层交互需要独立任务复现后，才能进入更细的机制分析。

这仍然可以形成一篇负结果和方法学贡献明确的论文，但核心机制结论必须保持为“当前实验尚未定位”，不能把候选交互写成已证实电路。

## 6. 下一步

下一轮不再扩大 hidden-state 层扫描。优先做 Qwen2.5 候选交互的独立任务复现：

- 新构造至少 24 个难 Relevant 任务对；
- 保持四位置排列和同一五/六条件；
- Qwen2.5、Qwen3、Qwen3.5 同时运行；
- 预注册任务对级主比较；
- 只有 Qwen2.5 的 rules-only 正效应在新任务上仍然存在，才重新进入 hidden-state 和多 token 激活干预。

## 7. 可复核文件

- Qwen3 分析：[round80_qwen3_pair_loo.json](outputs/round80_qwen3_pair_loo.json)
- Qwen2.5 分析：[round80_qwen25_pair_loo.json](outputs/round80_qwen25_pair_loo.json)
- Qwen3.5 分析：[round80_qwen35_pair_loo.json](outputs/round80_qwen35_pair_loo.json)
- 分析脚本：[analyze_round80_pair_loo.py](../../analyze_round80_pair_loo.py)
- 三模型行为 bootstrap：[round76_hard_relevant_bootstrap.json](outputs/round76_hard_relevant_bootstrap.json)
