# 第二十五轮：问题末尾 activation patching

## 实验目的

第二十四轮发现 `non-unknown-only` 在问题文本末尾的隐藏状态对逐题规则条件有预测力。本轮进一步做局部因果干预：把 `non-unknown-only` 条件在问题末尾的隐藏状态，替换到同一道题的 `format-control` 条件中，并与同距离的随机替换比较。

本轮只使用真实预训练模型 Qwen3-0.6B BF16，没有量化、训练或权重修改。

## 设计

- 任务：V23 诊断集每个题族取一个位置变体，共 24 道题。
  - uncertainty：12 道
  - operations：12 道
- 源条件：`project-tracker_non_unknown_only.md`
- 目标条件：format-control
- 目标位置：问题文本最后一个 token
- 层：第 14 层、第 21 层
- 干预条件：
  - `baseline_format`：不干预
  - `source_nonunknown`：用同题源条件的隐藏状态直接替换
  - `random_equal_norm`：从目标状态出发，加入与源目标差值相同 L2 范数的随机方向

替换发生在 Transformer block 输出的对应位置。选项仍然用原实验的逐选项平均 log-probability 评分。

## 结果

### 第 14 层

| 类别 | baseline 准确率 | source 替换准确率 | random 等范数准确率 | baseline margin | source margin |
|---|---:|---:|---:|---:|---:|
| uncertainty | 5/12 = 41.7% | 6/12 = 50.0% | 5/12 = 41.7% | 0.312 | 0.353 |
| operations | 7/12 = 58.3% | 7/12 = 58.3% | 7/12 = 58.3% | 0.123 | 0.095 |

### 第 21 层

| 类别 | baseline 准确率 | source 替换准确率 | random 等范数准确率 | baseline margin | source margin |
|---|---:|---:|---:|---:|---:|
| uncertainty | 5/12 = 41.7% | 6/12 = 50.0% | 5/12 = 41.7% | 0.312 | 0.333 |
| operations | 7/12 = 58.3% | 7/12 = 58.3% | 7/12 = 58.3% | 0.123 | 0.120 |

两层的准确率变化完全一致：同一个 uncertainty 题从错误变正确；operations 没有题目改变。source 替换带来的正确率变化也没有被随机等范数替换复现。两层的源目标差值范数分别约为：

- 第 14 层：平均 17.93，范围 13.05–27.55。
- 第 21 层：平均 57.90，范围 43.90–93.14。

## 解释边界

这轮提供了比相关性更强的证据：问题末尾状态被替换后，行为确实发生了可复现的逐题变化，而且随机等范数替换没有产生相同的准确率变化。

但结果不支持把该状态称为 `project-tracker` 的 operations 特异机制。干预只影响了 uncertainty 类别的一个题，并且没有提升 operations。更谨慎的解释是：该状态包含会影响项目跟踪判断的共享或任务语义信息，其中一部分能够改变不确定性处理；它可能仍然混合了问题语义、规则上下文和决策边界信息。

此外，24 道题仍然很少，单个题就占一个类别 8.3 个百分点。这轮应视为机制候选筛选，不是稳定因果效应的确认。

## 下一步

1. 做反向 patch：把同题 `format-control` 状态替换到 `non-unknown-only`，看 uncertainty 的改变是否反向消失或退化。
2. 在 V23 的全部 48 道题上复现当前最小干预，避免单个位置变体决定结果。
3. 增加 `unknown-only` 源状态和跨类别 source→target 对照，区分共享信息、规则信息和题目语义。
4. 只有当同一方向在独立题集上稳定改变预先指定的类别，才进入多模型横向 patching。

## 原始文件

- [干预脚本](../../activation_patch_probe.py)
- [patch 任务集](../../project_tracker_v23_patch_tasks.json)
- [逐题结果](./outputs/round25_activation_patch.jsonl)
- [元数据](./outputs/round25_activation_patch.meta.json)
- [GPU guard](./outputs/round25_activation_patch_guard.json)
