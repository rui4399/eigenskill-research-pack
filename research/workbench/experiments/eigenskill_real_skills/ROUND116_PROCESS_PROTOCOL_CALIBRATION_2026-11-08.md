# ROUND116：三阶段过程选择协议校准

日期：2026-11-08  
目标：在进入跨模型过程解释前，检查四选一 log-prob 协议是否对不同模型产生答案位置偏置。

## 1. 发现的问题

ROUND106 的原协议在提示末尾使用 `Return exactly one uppercase option letter.`。在 Qwen3-0.6B 与 Qwen3.5-0.8B 的 96 题全量运行中，三条件、三阶段几乎全部预测为 `A`，而四个答案位置各有 24 道题。因此 25% 准确率是位置偏置，不能当作模型行为结果。

逐题诊断显示，把提示尾部改成 `Answer:` 后，Qwen3 的候选字母 log-prob 出现明显区分，不再固定选择 A。脚本 `round104_process_choice_hidden.py` 已采用该协议。

## 2. 修复协议试跑

数据：ROUND81 前 6 个任务对的 24 道位置变体任务；三条件；三阶段；不采集隐藏状态以降低显存压力。

### Qwen3-0.6B（ROUND114）

| 条件 | 阶段1 | 阶段2 | 阶段3 | 阶段1预测位置分布 |
|---|---:|---:|---:|---|
| Format-control | 24/24 | 22/24 | 20/24 | A/B/C/D = 6/6/6/6 |
| Full | 22/24 | 21/24 | 21/24 | 7/6/7/4 |
| Wrong | 19/24 | 20/24 | 20/24 | 7/7/9/1 |

Qwen3 的位置分布已不再退化为单一字母，但小样本结果只用于协议验证，不用于能力结论。

### Qwen3.5-0.8B（ROUND115）

| 条件 | 阶段1 | 阶段2 | 阶段3 | 阶段1预测位置分布 |
|---|---:|---:|---:|---|
| Format-control | 9/24 | 22/24 | 24/24 | A/B/C/D = 21/2/1/0 |
| Full | 21/24 | 23/24 | 24/24 | 8/7/6/3 |
| Wrong | 20/24 | 23/24 | 24/24 | 10/6/5/3 |

Qwen3.5 的 Full/Wrong 条件已覆盖多个位置，但 Format-control 第一阶段仍有明显 A 偏置。这个条件不能直接作为无 Skill 基线与其他模型比较。

## 3. 资源与运行状态

此前全量重跑曾因隐藏状态输出造成显存峰值，并且 guard 杀子进程后留下孤儿进程。已按 PID 清理实验 wrapper 与子进程，GPU 恢复到约 0.77 GiB 使用量。新增 `--no-hidden` 选项后，24 题行为试跑均完成并保存 JSONL 与 guard 记录。

## 4. 当前可用结论

1. 原始字母尾部协议对 Qwen3/Qwen3.5 不可用，旧的 ROUND109/110 全量结果必须排除。
2. `Answer:` 是更好的协议起点，但还没有证明对所有模型和所有条件都位置无偏。
3. Qwen3 的修复协议已经通过小规模非退化检查；Qwen3.5 仍需校准 Format-control。
4. 在协议校准完成前，不进行跨模型阶段增益、阶段转移或激活干预的正式比较。

## 5. 下一步

下一轮做位置校准，而不是继续扩大任务数：

- 对每个模型和条件测量 A/B/C/D 的位置先验；
- 引入四种等价的选项标签排列与标签打乱控制；
- 比较原始字母评分、位置先验校正评分和语义选项评分；
- 只有当 Format/Full/Wrong 三个条件都不再由单一标签主导时，才恢复 96 题全量过程实验；
- 过程实验通过后，再只对具有跨模型行为差异的阶段采集隐藏状态并实施等范数激活干预。

原始结果：

- `outputs/round109_qwen3_process_choice_all.jsonl`、`outputs/round110_qwen35_process_choice_all.jsonl`：原协议，全 A，排除；
- `outputs/round114_qwen3_protocol24.jsonl`、`outputs/round115_qwen35_protocol24.jsonl`：`Answer:` 修复协议试跑；
- `outputs/round114_qwen3_protocol24_guard.json`、`outputs/round115_qwen35_protocol24_guard.json`：GPU guard 记录。
