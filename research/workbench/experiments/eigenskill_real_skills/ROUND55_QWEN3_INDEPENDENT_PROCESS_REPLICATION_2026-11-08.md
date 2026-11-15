# 第55轮：Qwen3-0.6B 独立 Relevant 过程干预复现

日期：2026-11-08  
模型：Qwen3-0.6B，BF16，无量化，无权重修改  
阶段：第二阶段“下一步诊断或验证动作”

## 1. 实验目的

第52轮在 R48 的 8 个新 Relevant 任务上观察到完整过程 span 2 次修复、0 次回归。第55轮改用 R41 的独立 Relevant 任务池，保持第52轮的层数、span 长度、干预位置和评分方式不变，检验该信号能否跨任务复现。

## 2. 实验规模与协议

- R41 的 16 个 Relevant 基础任务，四个位置变体，共 64 个位置任务；
- `baseline_format`、`full_stage2_source`、`random_equal_norm` 三种条件；
- 第 11 层，第二阶段回答末尾连续 4 token；
- 第三阶段四选一答案 token 的 log-prob margin 评分；
- 共 192 条记录；
- GPU guard 通过，未触发保护；峰值显存约 3284 MiB / 8151 MiB，峰值 GPU 利用率 82%。

## 3. 结果

| 干预 | 正确率 | 平均 margin | 相对 baseline 的预测变化 |
|---|---:|---:|---:|
| baseline format | 95.3%（61/64） | 1.23 | — |
| full stage2 source | 93.8%（60/64） | 1.29 | 3/64 |
| random equal norm | 92.2%（59/64） | 1.28 | 4/64 |

完整 Skill span 的 3 次变化为 1 次修复、2 次回归：

- `r41-relevant-08-position-3`：正确变错误；
- `r41-relevant-11-position-1`：错误变正确；
- `r41-relevant-13-position-0`：正确变错误。

随机 span 的 4 次变化为 1 次修复、3 次回归。目标 span 和随机 span 的平均 margin 变化都为 `+0.06`；平均绝对变化分别为 `0.19` 和 `0.17`。

## 4. 与 R52 的独立复现比较

| 任务池 | baseline | full span | random span | full 变化 | 目标相对随机 |
|---|---:|---:|---:|---:|---:|
| R48 新 Relevant（R52，32 个任务） | 87.5% | 93.8% | 90.6% | 2 修复、0 回归 | 多 1 个净修复 |
| R41 独立 Relevant（R55，64 个任务） | 95.3% | 93.8% | 92.2% | 1 修复、2 回归 | 目标净效应更差 |

R52 的正向净变化没有在 R55 的独立任务池复现。R55 中随机 span 的变化次数更多，但也主要是回归；目标 span 和随机 span 的 margin 增幅相同，说明 margin 的提高不能直接解释为能力改善。

## 5. 当前判断

这轮否定了“Qwen3-0.6B 的目标过程 span 在当前协议下具有稳定正向净效应”的较强解释。更合适的结论是：过程 span 替换确实能改变少量答案的 margin 或预测，但变化方向依赖任务，目标 span 没有稳定超过随机等范数干预。

R52 的两个修复更可能是任务池特定的小样本现象，或者过程 span 对个别答案边界的普通扰动。当前仍没有 Skill 特异性因果机制的证据，也没有理由继续扩大同一单层四 token 替换的样本量。

## 6. 下一步研究决策

过程级静态 span 替换路线暂时停止扩展。下一步转向更直接的行为交互分析：用三模型、多个真实 Skill、Relevant/Irrelevant/Conflicting 关系和未见任务，估计任务级模型–Skill 交互残差，并以任务簇 bootstrap 做区间。只有先得到可复现的行为交互，才值得重新设计干预对象，例如按执行步骤提取状态差异并在整段决策轨迹上做替换。

## 7. 可复核文件

- 结果：[round55_qwen3_independent_process_patch.jsonl](outputs/round55_qwen3_independent_process_patch.jsonl)
- GPU guard：[round55_qwen3_independent_process_guard.json](outputs/round55_qwen3_independent_process_guard.json)
- 脚本：[round50_process_stage2_patch.py](../../round50_process_stage2_patch.py)
- R52：[ROUND52_QWEN3_PROCESS_REPLICATION_2026-11-08.md](ROUND52_QWEN3_PROCESS_REPLICATION_2026-11-08.md)
