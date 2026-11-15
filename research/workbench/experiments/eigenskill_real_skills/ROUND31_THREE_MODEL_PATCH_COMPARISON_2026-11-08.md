# 第三十一轮：三模型 activation patch 横向比较

## 目的

第三十轮完成了 Qwen3-0.6B 的 `unknown-only` 对照。本轮将相同的 216 题池、prompt、问题末尾 patch 位置和 source/random 对照扩展到三个本地 BF16 预训练模型，检验局部 patch 效应是否具有模型依赖性。

## 模型与实现

| 模型 | 文本层数 | patch 层 | 运行实现 |
|---|---:|---:|---|
| Qwen3-0.6B | 28 | 14、21 | SDPA |
| Qwen2.5-1.5B-Instruct | 28 | 14、21 | SDPA |
| Qwen3.5-0.8B | 24 | 14、21 | PyTorch fallback |

Qwen3.5-0.8B 的 fast-path 依赖在当前环境没有安装，因此使用 Transformers 的可运行回退实现。三者均为 BF16、无量化、无训练、无权重修改。

每个模型均运行：

\[
216\text{ tasks}\times2\text{ layers}\times3\text{ conditions}=1296\text{ records}
\]

## 条件

- 目标：format-control
- 源：`non-unknown-only`
- 位置：问题末尾 token
- baseline：不替换
- source：同题源状态替换
- random：同题同位置等范数随机替换

## 三模型类别结果

### 第 14 层

| 模型 | 类别 | baseline | source | random |
|---|---|---:|---:|---:|
| Qwen3-0.6B | uncertainty | 24/60 = 40.0% | 26/60 = 43.3% | 24/60 = 40.0% |
| Qwen3-0.6B | operations | 30/60 = 50.0% | 30/60 = 50.0% | 30/60 = 50.0% |
| Qwen2.5-1.5B | uncertainty | 25/60 = 41.7% | 27/60 = 45.0% | 25/60 = 41.7% |
| Qwen2.5-1.5B | operations | 29/60 = 48.3% | 29/60 = 48.3% | 29/60 = 48.3% |
| Qwen3.5-0.8B | uncertainty | 17/60 = 28.3% | 17/60 = 28.3% | 17/60 = 28.3% |
| Qwen3.5-0.8B | operations | 27/60 = 45.0% | 27/60 = 45.0% | 27/60 = 45.0% |

### 第 21 层

| 模型 | 类别 | baseline | source | random |
|---|---|---:|---:|---:|
| Qwen3-0.6B | uncertainty | 24/60 = 40.0% | 26/60 = 43.3% | 24/60 = 40.0% |
| Qwen3-0.6B | operations | 30/60 = 50.0% | 30/60 = 50.0% | 30/60 = 50.0% |
| Qwen2.5-1.5B | uncertainty | 25/60 = 41.7% | 25/60 = 41.7% | 25/60 = 41.7% |
| Qwen2.5-1.5B | operations | 29/60 = 48.3% | 29/60 = 48.3% | 29/60 = 48.3% |
| Qwen3.5-0.8B | uncertainty | 17/60 = 28.3% | 17/60 = 28.3% | 17/60 = 28.3% |
| Qwen3.5-0.8B | operations | 27/60 = 45.0% | 27/60 = 45.0% | 27/60 = 45.0% |

## 逐题族翻转

按 96 个基础题族统计 source patch：

| 模型 | 层 | source 翻转记录 | source 翻转题族 | random 翻转题族 |
|---|---:|---:|---|---|
| Qwen3-0.6B | 14 | 2/216 | 1：`diagnostic_v23_uncertainty_12` | 1：`project_tracker_v18_12` |
| Qwen3-0.6B | 21 | 2/216 | 1：`diagnostic_v23_uncertainty_12` | 0 |
| Qwen2.5-1.5B | 14 | 6/216 | 2：`project_tracker_v17_04`、`diagnostic_v23_uncertainty_12` | 1：`project_tracker_v17_04` |
| Qwen2.5-1.5B | 21 | 4/216 | 1：`project_tracker_v17_04` | 1：`project_tracker_v17_04` |
| Qwen3.5-0.8B | 14 | 0/216 | 0 | 0 |
| Qwen3.5-0.8B | 21 | 0/216 | 0 | 0 |

Qwen2.5-1.5B 的第 14 层有两个 source 翻转题族，但 `project_tracker_v17_04` 同时也是随机对照翻转的题族。因此不能把这个题族的 source 翻转单独解释成 Skill 特异机制。Qwen3.5-0.8B 没有出现离散翻转。

## margin 结果

source 的平均 margin 改变量：

| 模型 | 层 14 | 层 21 |
|---|---:|---:|
| Qwen3-0.6B | -0.0046 | +0.0023 |
| Qwen2.5-1.5B | +0.0069 | -0.0001 |
| Qwen3.5-0.8B | +0.0011 | +0.0070 |

三个模型的平均改变量都很小，且方向随模型和层位改变。Qwen3.5-0.8B 第 21 层有正向 margin 改变，但没有产生任何预测翻转。

## 解释

本轮出现了模型间差异：

- Qwen3-0.6B：局部 V23 uncertainty 题族发生 source 翻转。
- Qwen2.5-1.5B：第 14 层多一个旧题族出现翻转，但随机对照也翻转该题族。
- Qwen3.5-0.8B：没有离散翻转。

这与模型 × Skill × Task 交互假设相容，但证据还不够支持模型特异的内部机制，因为：

1. source 翻转数量很少。
2. 部分 source 翻转被 random 对照复现。
3. 结果集中在少数题族。
4. 三个模型没有统一的类别级 margin 方向。
5. 当前层位使用绝对层号，尚未做深度归一化扫描。

因此，本轮最稳妥的论文级结论是：模型确实表现出不同的局部敏感性，但尚未发现可跨模型迁移的 Skill 特异因果方向。

## 下一步

1. 对三个模型做层深归一化扫描，例如 25%、50%、75% 深度，而不只比较绝对层 14/21。
2. 保持同一题族 bootstrap，计算 model × source × category 的交互区间。
3. 对 Qwen2.5-1.5B 的 `project_tracker_v17_04` 做独立新题族复核，避免把 random 同样能翻转的题族当作证据。
4. 如果深度归一化后仍没有跨题族 source-specific 效应，就把“局部模型依赖但不可迁移”作为主要可解释性结论。

## 原始文件

- [三模型题池](../../project_tracker_round29_pool.json)
- [Qwen3-0.6B 结果](./outputs/round29_pool_patch.jsonl)
- [Qwen2.5-1.5B 结果](./outputs/round31_qwen25_patch.jsonl)
- [Qwen3.5-0.8B 结果](./outputs/round31_qwen35_patch.jsonl)
- [Qwen2.5-1.5B GPU guard](./outputs/round31_qwen25_patch_guard.json)
- [Qwen3.5-0.8B GPU guard](./outputs/round31_qwen35_patch_guard.json)
