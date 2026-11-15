# 第52轮：Qwen3-0.6B 过程级干预复现

日期：2026-11-08  
模型：Qwen3-0.6B，BF16，无量化，无权重修改  
阶段：第二阶段“下一步诊断或验证动作”

## 1. 实验目的

第51轮在 Qwen3.5-0.8B 上把 `systematic-debugging` 的第二阶段回答末尾连续 4 token 注入 format-control 条件，完整 Skill span 一修一退，净准确率没有变化。本轮保持任务、Skill、层、span 长度和评分方法不变，只更换为 Qwen3-0.6B，检验该结果是否依赖模型规模或模型家族。

## 2. 实验规模与协议

- R48 的 8 个 Relevant 原始任务的四个位置变体，共 32 个位置平衡任务；
- `baseline_format`：format-control，不做替换；
- `full_stage2_source`：从完整 `systematic-debugging` 条件提取第二阶段回答 span；
- `random_equal_norm`：等长度、等范数的随机过程 span；
- 第 11 层；
- 第二阶段回答末尾连续 4 token；
- 用第三阶段四选一答案 token 的 log-prob margin 评分；
- 共 96 条记录；
- GPU guard 通过，未触发保护；峰值显存约 3243 MiB / 8151 MiB，峰值 GPU 利用率 64%。

## 3. 结果

| 干预 | 正确率 | 平均 margin | 相对 baseline 的预测变化 |
|---|---:|---:|---:|
| baseline format | 87.5%（28/32） | 0.92 | — |
| full stage2 source | 93.8%（30/32） | 0.99 | 2/32 |
| random equal norm | 90.6%（29/32） | 0.92 | 1/32 |

完整 Skill 过程 span 的两个预测变化均为修复：

- `r48-rel-06-position-2`：修复为正确答案；
- `r48-rel-07-position-3`：修复为正确答案。

随机 span 有 1 次预测变化，也为修复，没有回归。完整 span 相对 baseline 的平均 margin 变化为 `+0.07`，平均绝对变化为 `0.21`；随机 span 分别为 `-0.01` 和 `0.17`。

## 4. 与第51轮的横向比较

| 模型 | baseline | full span | 净准确率变化 | full 预测变化 |
|---|---:|---:|---:|---:|
| Qwen3.5-0.8B（R51） | 81.2% | 81.2% | 0.0 pp | 1 修复、1 回归 |
| Qwen3-0.6B（R52） | 87.5% | 93.8% | +6.3 pp | 2 修复、0 回归 |

Qwen3-0.6B 在这一批 32 个位置任务上出现了正向净变化，而 Qwen3.5-0.8B 没有出现净变化。这个差异与模型依赖的过程干预响应相容，但样本只有 32 个任务，且随机对照也修复了 1 个任务，因此还不能把它解释为 Skill 特异性因果效应。目标 span 比随机 span 多修复 1 个任务，仍需要独立任务复现。

## 5. 当前判断

这轮改变了上一轮的结论强度：过程级 span 替换不是在所有模型上都完全无效。Qwen3-0.6B 出现了小规模正向信号，说明模型间可能存在过程表征可干预性的差异。

但这还没有证明注入的是 `systematic-debugging` 的特异机制，原因有三点：

1. 完整 span 只改变 2/32 个预测；
2. 等范数随机 span 也改变并修复了 1/32 个预测；
3. 目标方向与随机方向的差异只有 1 个任务，未经过独立任务和任务级区间验证。

因此，当前最准确的结论是：在固定的过程级协议下，Qwen3-0.6B 比 Qwen3.5-0.8B 对目标过程 span 表现出更强的行为敏感性；“Skill 特异性过程机制”仍未得到因果证明。

## 6. 下一步

下一轮应把完全相同的过程协议迁移到 Qwen2.5-1.5B，形成三模型横向比较，并同时保留随机 span 与未见任务。若 Qwen3-0.6B 的正向信号在独立任务上仍超过随机对照，再对该模型做更大的 Relevant 任务池和跨层扫描；若信号消失，则将本轮视为小样本过程干预波动。

## 7. 可复核文件

- 结果：[round52_qwen3_process_patch.jsonl](outputs/round52_qwen3_process_patch.jsonl)
- GPU guard：[round52_qwen3_process_guard.json](outputs/round52_qwen3_process_guard.json)
- 脚本：[round50_process_stage2_patch.py](../../round50_process_stage2_patch.py)
- 对照报告：[ROUND51_PROCESS_REPLICATION_2026-11-08.md](ROUND51_PROCESS_REPLICATION_2026-11-08.md)
