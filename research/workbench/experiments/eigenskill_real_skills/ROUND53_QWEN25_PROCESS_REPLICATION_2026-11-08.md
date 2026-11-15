# 第53轮：Qwen2.5-1.5B 过程级干预复现

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct，BF16，无量化，无权重修改  
阶段：第二阶段“下一步诊断或验证动作”

## 1. 实验目的

本轮将第51、52轮的过程级干预协议迁移到 Qwen2.5-1.5B，完成三模型横向比较。任务、完整 Skill、错误 Skill、层数、span 长度和评分方法均保持一致。

## 2. 实验规模与协议

- R48 的 8 个 Relevant 原始任务的四个位置变体，共 32 个位置平衡任务；
- `baseline_format`：format-control，不做替换；
- `full_stage2_source`：完整 `systematic-debugging` 条件的第二阶段回答 span；
- `random_equal_norm`：等长度、等范数的随机过程 span；
- 第 11 层，第二阶段回答末尾连续 4 token；
- 用第三阶段四选一答案 token 的 log-prob margin 评分；
- 共 96 条记录；
- GPU guard 通过，未触发保护；峰值显存约 5441 MiB / 8151 MiB，峰值 GPU 利用率 96%。

## 3. 结果

| 干预 | 正确率 | 平均 margin | 相对 baseline 的预测变化 |
|---|---:|---:|---:|
| baseline format | 84.4%（27/32） | 1.69 | — |
| full stage2 source | 84.4%（27/32） | 1.68 | 0/32 |
| random equal norm | 84.4%（27/32） | 1.70 | 0/32 |

目标过程 span 和随机 span 都没有改变任何一个任务的离散预测。相对 baseline 的平均 margin 变化分别为 `-0.01` 和 `+0.01`，平均绝对变化分别为 `0.18` 和 `0.12`。

## 4. 三模型横向比较

| 模型 | baseline | full span | random span | full 净变化 | full 预测变化 |
|---|---:|---:|---:|---:|---:|
| Qwen3.5-0.8B（R51） | 81.2% | 81.2% | 78.1% | 0.0 pp | 1 修复、1 回归 |
| Qwen3-0.6B（R52） | 87.5% | 93.8% | 90.6% | +6.3 pp | 2 修复、0 回归 |
| Qwen2.5-1.5B（R53） | 84.4% | 84.4% | 84.4% | 0.0 pp | 0/32 |

三模型在同一过程协议下的响应不同。Qwen3-0.6B 的目标 span 产生了两个修复，Qwen3.5-0.8B 产生一修一退，Qwen2.5-1.5B 没有离散预测变化。这说明模型的过程表征对替换的敏感性可能与模型有关，但当前数据量还不足以判断这种敏感性是否对应 Skill 特异机制。

## 5. 当前判断

这一轮没有复现 Qwen3-0.6B 的正向净变化。三模型结果支持“过程级干预响应具有模型依赖性”这一候选现象，但还不支持“目标 Skill 过程 span 能稳定改善行为”。随机 span 在 Qwen3-0.6B 上也修复 1 题，Qwen3.5 上改变 3 题，说明离散变化对小样本和干预位置很敏感。

最稳妥的阶段结论是：真实 Skill 执行阶段会产生可测的隐藏状态差异，部分模型的过程 span 替换也能改变输出 margin；但在当前三模型、32 个任务、单层单 span 协议下，没有得到跨模型、跨任务的 Skill 特异因果效应。

## 6. 下一步

先做一次三模型的汇总分析，把目标 span 与随机 span 的逐题变化、margin 变化和任务位置因素放到同一数据表中，计算配对 bootstrap 区间。随后只对 Qwen3-0.6B 做独立 Relevant 任务复现；如果独立任务仍保持目标 span 超过随机 span 的差异，再扩大到多层和多过程位置。若独立复现失败，应把该信号记录为小样本模型特异波动，暂缓更复杂的激活替换和权重编辑。

## 7. 可复核文件

- 结果：[round53_qwen25_process_patch.jsonl](outputs/round53_qwen25_process_patch.jsonl)
- GPU guard：[round53_qwen25_process_guard.json](outputs/round53_qwen25_process_guard.json)
- 脚本：[round50_process_stage2_patch.py](../../round50_process_stage2_patch.py)
- Qwen3.5 对照：[ROUND51_PROCESS_REPLICATION_2026-11-08.md](ROUND51_PROCESS_REPLICATION_2026-11-08.md)
- Qwen3-0.6B 对照：[ROUND52_QWEN3_PROCESS_REPLICATION_2026-11-08.md](ROUND52_QWEN3_PROCESS_REPLICATION_2026-11-08.md)
