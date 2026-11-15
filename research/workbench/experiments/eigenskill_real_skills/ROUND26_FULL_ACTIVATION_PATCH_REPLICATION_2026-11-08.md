# 第二十六轮：全 V23 activation patching 复核

## 目的

第二十五轮在每个题族取一个位置变体，发现 `non-unknown-only` 到 `format-control` 的问题末尾状态替换只改变了 uncertainty 条件的一道题。为检查这是否能跨选项位置复现，本轮在 V23 全部 48 道题上重复同一干预。

## 实验设置

- 模型：Qwen3-0.6B，本地 BF16 预训练权重
- 任务：V23 全部 48 道题
  - uncertainty 24 道
  - operations 24 道
- 源：`project_tracker_non_unknown_only.md`
- 目标：format-control
- 位置：问题文本最后一个 token
- 层：14、21
- 对照：同题同位置随机等范数替换
- 总记录：48 × 2 层 × 3 条件 = 288 条
- 无量化、无训练、无权重修改

## 结果

| 层 | 类别 | baseline | source 替换 | random 等范数 | source 改变题数 |
|---:|---|---:|---:|---:|---:|
| 14 | uncertainty | 10/24 = 41.7% | 12/24 = 50.0% | 10/24 = 41.7% | 2/24 |
| 14 | operations | 14/24 = 58.3% | 14/24 = 58.3% | 14/24 = 58.3% | 0/24 |
| 21 | uncertainty | 10/24 = 41.7% | 12/24 = 50.0% | 10/24 = 41.7% | 2/24 |
| 21 | operations | 14/24 = 58.3% | 14/24 = 58.3% | 14/24 = 58.3% | 0/24 |

两层的变化完全相同。被修复的两条记录是：

- `diagnostic_v23_uncertainty_12_1`：D → C，错误变正确
- `diagnostic_v23_uncertainty_12_2`：C → B，错误变正确

这两个记录是同一个基础题族的两个选项位置变体。随机等范数替换在两层、两类中都没有改变任何题目的正确性。

## 解释

这轮复核了三点：

1. 直接替换某个问题末尾状态可以改变模型的选项决策。
2. 这个改变没有被同范数随机方向复现，因此不是简单的扰动幅度效应。
3. 但效应集中在一个基础题族的两个位置变体，且只发生在 uncertainty；它没有跨题族复现，也没有改善 operations。

因此，当前最稳妥的结论是：`non-unknown-only` 的问题末尾状态包含某种能够影响特定不确定性判断的上下文信息。现有数据不能把它命名为 project-tracker 的一般规则电路，也不能证明它是跨题族的类别级因果机制。

这也暴露了当前 V23 的设计限制：位置变体虽然能检验选项位置混淆，但同一题族的两个变体仍共享完全相同的语义内容，不能当作两个独立任务。

## 下一步

1. 做反向 patch：`format-control` → `non-unknown-only`，检查该题族是否出现反向退化。
2. 在 V17/V18/V23 的独立题族中寻找相同的“不确定状态”结构，而不是继续增加同一题族的变体。
3. 加入 `unknown-only` 源状态和跨类别 source→target 对照。
4. 将题族作为 bootstrap 单位；在至少多个独立题族上复现后，再讨论类别级因果效应。

## 原始文件

- [干预脚本](../../activation_patch_probe.py)
- [逐题结果](./outputs/round26_activation_patch.jsonl)
- [元数据](./outputs/round26_activation_patch.meta.json)
- [GPU guard](./outputs/round26_activation_patch_guard.json)
