# 第51轮：Relevant 全位置过程干预复现

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
阶段：第二阶段“下一步诊断或验证动作”

## 1. 实验规模

在 R50 的过程级干预协议基础上扩展到 R48 全部 8 个 Relevant 原始任务的四个位置变体：

- 32 个位置平衡任务；
- format-control、完整 Skill source、随机等范数过程 span；
- 第11层；
- 第二阶段回答末尾连续 4 token；
- 共 96 条记录；
- GPU guard 通过，显存峰值约 4625 MiB / 8151 MiB。

## 2. 结果

| 干预 | 正确率 | 平均 margin | 预测变化 |
|---|---:|---:|---:|
| baseline format | 81.2% | 0.24 | — |
| full stage2 source | 81.2% | 0.31 | 2/32 |
| random equal norm | 78.1% | 0.27 | 3/32 |

完整 Skill 过程 span 的两个预测变化分别为：

- `r48-rel-04-position-1`：正确变错误；
- `r48-rel-07-position-1`：错误变正确。

因此目标干预一修一退，净准确率为 0。随机过程 span 一次修复、两次退化，净效果为负。

## 3. 当前判断

在 32 个位置平衡 Relevant 任务上，过程级连续 span 的目标方向没有产生净行为收益。它提高了平均 margin，但提高 margin 不能保证答案更正确；R51 中目标方向同时造成了一个修复和一个退化。

这轮比 R50 更有判别力，因为四个位置变体都包含在内。当前证据仍不支持“真实 Skill 的执行阶段隐藏状态可以通过静态 span 替换控制行为”。

## 4. 下一步

下一轮把完全相同的 32 个任务和过程协议迁移到 Qwen3-0.6B，比较模型间的过程干预响应。如果两个模型都没有净效应，机制路线的主要结论将是跨模型负复现；如果只有一个模型出现方向特异效应，再针对该模型做独立任务留出。

## 5. 可复核文件

- 结果：[round51_process_patch.jsonl](outputs/round51_process_patch.jsonl)
- GPU guard：[round51_process_patch_guard.json](outputs/round51_process_patch_guard.json)
- 脚本：[round50_process_stage2_patch.py](../../round50_process_stage2_patch.py)
