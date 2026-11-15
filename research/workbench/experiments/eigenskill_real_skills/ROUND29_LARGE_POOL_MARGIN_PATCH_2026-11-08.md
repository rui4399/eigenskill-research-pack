# 第二十九轮：216 题池的 margin 与 activation patching

## 实验目的

第二十八轮的新题族没有出现预测翻转，但这可能是因为题目离决策边界较远。本轮把已有任务合并成更大的题池，同时记录连续 margin，区分：

- 状态替换完全没有作用；
- 状态替换改变了 margin，但不足以翻转答案；
- 状态替换在独立题族上稳定改变行为。

## 数据范围

合并了以下任务文件：

- V17：48 条
- V18：48 条
- V21：48 条
- V23：48 条
- V28：24 条

共 216 条任务记录。考虑到旧任务包含选项位置变体，按基础题族去重后共有 96 个基础题族：

- uncertainty：60 条记录
- operations：60 条记录
- 旧 V17/V18 未带类别标签的任务：96 条记录，单独标记为 `legacy_v17_v18`

实验记录数：

\[
216 \times 2 \text{ layers} \times 3 \text{ conditions}=1296
\]

模型为 Qwen3-0.6B BF16，无量化、无训练、无权重修改。

## 条件

- 目标：format-control
- 源：`non-unknown-only`
- 位置：问题末尾 token
- 层：14、21
- baseline：目标条件不替换
- source：用同题源条件状态替换
- random：同题同位置等范数随机替换

## 结果：类别汇总

### 第 14 层

| 类别 | baseline | source 替换 | random 等范数 | baseline margin | source margin |
|---|---:|---:|---:|---:|---:|
| uncertainty | 24/60 = 40.0% | 26/60 = 43.3% | 24/60 = 40.0% | -0.0247 | -0.0049 |
| operations | 30/60 = 50.0% | 30/60 = 50.0% | 30/60 = 50.0% | 0.0610 | 0.0527 |
| legacy V17/V18 | 36/96 = 37.5% | 36/96 = 37.5% | 37/96 = 38.5% | -0.1044 | -0.1218 |

### 第 21 层

| 类别 | baseline | source 替换 | random 等范数 | baseline margin | source margin |
|---|---:|---:|---:|---:|---:|
| uncertainty | 24/60 = 40.0% | 26/60 = 43.3% | 24/60 = 40.0% | -0.0247 | -0.0108 |
| operations | 30/60 = 50.0% | 30/60 = 50.0% | 30/60 = 50.0% | 0.0610 | 0.0609 |
| legacy V17/V18 | 36/96 = 37.5% | 36/96 = 37.5% | 36/96 = 37.5% | -0.1044 | -0.1078 |

## 逐题与题族结果

原始记录层面：

- 第 14 层 source 替换改变 2/216 条记录。
- 第 21 层 source 替换改变 2/216 条记录。
- 两层的 2 条 source 翻转都来自同一个基础题族：`diagnostic_v23_uncertainty_12` 的两个选项位置变体。
- 第 14 层 random 替换改变 1/216 条记录，来自另一个基础题族 `project_tracker_v18_12` 的一个位置变体。
- 第 21 层 random 替换没有翻转记录。

按基础题族去重后：

| 层 | source 翻转题族 | random 翻转题族 |
|---:|---|---|
| 14 | 1/96：`diagnostic_v23_uncertainty_12` | 1/96：`project_tracker_v18_12` |
| 21 | 1/96：`diagnostic_v23_uncertainty_12` | 0/96 |

## 连续 margin 结果

source 替换虽然很少造成离散翻转，但确实改变了部分 margin：

- 第 14 层 source 的平均 margin 改变量：-0.00455，标准差 0.04990。
- 第 21 层 source 的平均 margin 改变量：+0.00231，标准差 0.03065。
- 第 14 层有 61/216 条记录的绝对 margin 改变量超过 0.05，12 条超过 0.10。
- 第 21 层有 8/216 条记录的绝对 margin 改变量超过 0.05，4 条超过 0.10。

这些连续变化不能直接解释为 Skill 机制，因为随机等范数替换也会改变部分 margin。它们目前只能说明问题末尾状态对选项评分存在输入依赖的影响。

## 解释

这轮扩大了记录数，但没有扩大独立题族上的因果复现证据。最重要的结论是：

1. source patch 的离散行为效应仍然集中在一个 V23 uncertainty 题族。
2. operations 没有出现 source 翻转。
3. source 的连续 margin 变化存在，但方向在题目之间不一致，平均效应接近 0。
4. 随机等范数 patch 也能造成少量 margin 变化和一个偶然翻转，因此不能只用“有翻转”作为机制证据。
5. 216 条记录不能当作 216 个独立样本；题族级结果只有 96 个单位，而且绝大多数题族没有翻转。

当前最稳妥的表述仍然是：问题末尾表示对部分靠近决策边界的题目具有局部因果影响，但尚未证明存在跨题族、跨任务稳定的 project-tracker 规则表征。

## 下一步

第三十轮应从“题目级翻转”转向预先定义的连续表征检验：

1. 对每个基础题族报告 source、unknown-only 和 random 的 margin 改变量。
2. 用题族 bootstrap 估计类别级平均 margin 效应和置信区间。
3. 使用独立任务集检验 source margin 改变量的方向是否能预测行为改善。
4. 在通过题族级复核前，不做权重编辑，也不把单个题族翻转写成 Skill 电路。

## 原始文件

- [216 题池](../../project_tracker_round29_pool.json)
- [干预脚本](../../activation_patch_probe.py)
- [逐题结果](./outputs/round29_pool_patch.jsonl)
- [元数据](./outputs/round29_pool_patch.meta.json)
- [GPU guard](./outputs/round29_pool_patch_guard.json)
