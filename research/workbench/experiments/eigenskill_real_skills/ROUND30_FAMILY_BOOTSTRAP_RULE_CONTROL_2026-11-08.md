# 第三十轮：题族级 bootstrap 与 unknown-only 对照

## 目的

第二十九轮发现 source patch 会改变连续 margin，但平均效应接近零，且离散翻转集中在单个 V23 题族。本轮在相同的 216 题池上加入 `unknown-only` 源状态，并以基础题族为 bootstrap 单位，检验 `non-unknown-only` 的效应是否超出：

- unknown-only 上下文效应；
- 随机等范数状态替换效应。

## 设置

- 模型：Qwen3-0.6B BF16
- 任务：216 条记录，去除选项位置变体后 96 个基础题族
- 目标：format-control
- 位置：问题末尾 token
- 层：14、21
- 源条件：
  - `non-unknown-only`
  - `unknown-only`
  - random equal norm
- 每个源条件保留逐题 margin 和正确率
- bootstrap：10,000 次，抽样单位为基础题族，不把同一题族的位置变体当独立题目

## 题族级平均 margin 改变量

### 第 14 层

| 类别 | non-unknown | unknown-only | random |
|---|---:|---:|---:|
| uncertainty | +0.01660 | +0.02178 | +0.01105 |
| operations | -0.00763 | +0.00128 | -0.01005 |
| legacy V17/V18 | -0.01746 | -0.01994 | -0.00292 |

### 第 21 层

| 类别 | non-unknown | unknown-only | random |
|---|---:|---:|---:|
| uncertainty | +0.01317 | +0.00942 | +0.00806 |
| operations | -0.00140 | +0.00071 | +0.00290 |
| legacy V17/V18 | -0.00346 | -0.00344 | -0.00008 |

## source-specific 对比

下面的区间是基础题族 bootstrap 的 95% 区间。

### 第 14 层

| 类别 | non-unknown − unknown | 95% 区间 | non-unknown − random | 95% 区间 |
|---|---:|---:|---:|---:|
| uncertainty | -0.00518 | [-0.02341, 0.01321] | +0.00556 | [-0.01416, 0.02494] |
| operations | -0.00891 | [-0.02424, 0.00607] | +0.00242 | [-0.01166, 0.01567] |
| legacy V17/V18 | +0.00248 | [-0.01183, 0.01706] | -0.01454 | [-0.03300, 0.00296] |

### 第 21 层

| 类别 | non-unknown − unknown | 95% 区间 | non-unknown − random | 95% 区间 |
|---|---:|---:|---:|---:|
| uncertainty | +0.00375 | [-0.00377, 0.01156] | +0.00510 | [-0.00405, 0.01572] |
| operations | -0.00210 | [-0.01095, 0.00602] | -0.00430 | [-0.01381, 0.00415] |
| legacy V17/V18 | -0.00002 | [-0.00882, 0.00862] | -0.00337 | [-0.01171, 0.00486] |

所有类别的 source-specific 区间都包含 0。第 21 层 uncertainty 的 non-unknown 平均 margin 为正，但其相对 unknown-only 和 random 的差异仍然没有脱离 bootstrap 噪声范围。

## 翻转结果

按基础题族统计：

- 第 14 层：non-unknown 翻转 1/96 个题族；unknown-only 翻转 1/96；random 翻转 1/96。
- 第 21 层：non-unknown 翻转 1/96 个题族；unknown-only 翻转 1/96；random 翻转 0/96。
- non-unknown 的翻转仍是 `diagnostic_v23_uncertainty_12`。

这个翻转计数不能单独说明规则特异性，因为 unknown-only 在同一题族级别也有翻转，而且样本中的离散翻转极少。

## 当前判断

本轮没有找到 `non-unknown-only` 超过 unknown-only 或随机等范数对照的稳定题族级效应。此前观察到的连续 margin 变化主要反映了上下文和输入状态对选项评分的影响，不能直接解释成 project-tracker 的操作规则机制。

当前可支持的最强表述是：

> Skill 上下文会在部分任务上改变模型的决策边界附近表示和选项 margin；在现有 96 个题族上，尚未观察到可稳定归因于具体规则内容的跨题族因果方向。

这使得 EigenSkill 的可解释性对象应继续建模为 `(model, skill, task, context, decision boundary)` 的交互，而不是单独的 Skill 向量。

## 下一步

1. 做跨模型复核：在同一题族池上运行 Qwen2.5-1.5B 和 Qwen3.5-0.8B 的行为与 margin patch。
2. 预先固定层位和位置，不根据某个模型的翻转结果挑选题目。
3. 继续以题族 bootstrap 作为主要不确定性估计。
4. 若多模型仍只出现题目局部效应，则把“固定 Skill 方向不可迁移”作为论文负结果，并转向模型 × Skill × Task 的行为交互解释。

## 原始文件

- [题池](../../project_tracker_round29_pool.json)
- [non-unknown 逐题结果](./outputs/round29_pool_patch.jsonl)
- [unknown-only 逐题结果](./outputs/round30_unknown_pool.jsonl)
- [bootstrap 汇总](./outputs/round30_family_bootstrap.json)
- [GPU guard](./outputs/round30_unknown_pool_guard.json)
