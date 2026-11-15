# 第二十七轮：反向 activation patching

## 目的

第二十六轮的正向替换把 `non-unknown-only` 状态写入 format-control，发现两个同一题族的 uncertainty 变体从错误变正确。为检查这个变化是否是可交换的规则方向，本轮做反向替换：把 format-only 状态写入 non-unknown-only，并使用同题同位置随机等范数替换作为对照。

## 设置

- 模型：Qwen3-0.6B，本地 BF16 预训练模型
- 任务：V23 全部 48 道题
- 源：`project_tracker_format_only.md`
- 目标：`project_tracker_non_unknown_only.md`
- 位置：问题末尾 token
- 层：14、21
- 条件：目标状态 baseline、format 源替换、随机等范数替换
- 总记录：288 条
- 无量化、无训练、无权重修改

## 结果

| 层 | 类别 | 目标 baseline | format 源替换 | random 等范数 | 源替换改变题数 |
|---:|---|---:|---:|---:|---:|
| 14 | uncertainty | 10/24 = 41.7% | 10/24 = 41.7% | 10/24 = 41.7% | 0/24 |
| 14 | operations | 20/24 = 83.3% | 20/24 = 83.3% | 20/24 = 83.3% | 0/24 |
| 21 | uncertainty | 10/24 = 41.7% | 10/24 = 41.7% | 10/24 = 41.7% | 0/24 |
| 21 | operations | 20/24 = 83.3% | 20/24 = 83.3% | 20/24 = 83.3% | 0/24 |

逐题预测也没有任何改变。相应的 margin 只发生很小的连续变化，没有跨过选项决策边界：

- 第 14 层 uncertainty：0.3205 → 0.3219；operations：0.8512 → 0.8484。
- 第 21 层 uncertainty：0.3205 → 0.3152；operations：0.8512 → 0.8646。

随机等范数替换同样没有改变任何题的正确性。

## 与正向 patch 合并后的判断

正向 patch：`non-unknown-only` → format-control，在两个相同基础题族的 uncertainty 位置变体上产生了错误到正确的变化。

反向 patch：format-control → `non-unknown-only`，没有让任何题目发生变化。

因此目前不能把这两个条件之间的差异描述为一个可交换的、稳定的技能方向。更谨慎的解释是：当目标上下文是 format-control 时，某些源状态恰好把特定题目的表示推过决策边界；在目标上下文已经包含规则时，同样位置的反向替换没有足够作用改变决策。

这仍然是局部因果影响的候选证据，但不支持“已经定位 project-tracker 规则机制”。正向改变集中在一个题族，也说明 V23 的位置变体不能替代独立题族复现。

## 下一步

1. 构造至少 12 个新的 uncertainty 基础题族，每个只保留一个任务，不再用选项位置变体扩充样本量。
2. 在这些新题族上预注册同一正向 patch 和反向 patch，使用题族 bootstrap。
3. 加入 `unknown-only` 源状态，检查正向变化是否只由非 unknown 规则产生。
4. 若新题族中仍能复现 source→format 的类别选择性，再转到 Qwen2.5-1.5B 与 Qwen3.5-0.8B 横向验证。

## 原始文件

- [干预脚本](../../activation_patch_probe.py)
- [逐题结果](./outputs/round27_reverse_patch.jsonl)
- [元数据](./outputs/round27_reverse_patch.meta.json)
- [GPU guard](./outputs/round27_reverse_patch_guard.json)
