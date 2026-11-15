# 三模型过程级干预比较：R51–R53

日期：2026-11-08  
协议：`systematic-debugging` 第二阶段回答末尾 4 token，Qwen chat template，第三阶段四选一答案 log-prob margin

## 汇总

| 模型 | 任务数 | baseline | full stage2 source | random equal norm | full 预测变化 | random 预测变化 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5-0.8B | 32 | 81.2% | 81.2% | 78.1% | 1 修复、1 回归 | 1 修复、2 回归 |
| Qwen3-0.6B | 32 | 87.5% | 93.8% | 90.6% | 2 修复、0 回归 | 1 修复、0 回归 |
| Qwen2.5-1.5B | 32 | 84.4% | 84.4% | 84.4% | 0/32 | 0/32 |

## 解释

三模型使用同一批 32 个位置平衡 Relevant 任务和同一层、同一 span 长度。Qwen3-0.6B 的目标 span 得到 +6.3 个百分点，Qwen3.5-0.8B 净变化为 0，Qwen2.5-1.5B 没有离散预测变化。这个模式说明干预响应存在模型依赖性候选信号。

目标 span 的跨模型结果不能直接被称为 Skill 特异机制。Qwen3-0.6B 的随机 span 也修复了 1 题；Qwen3.5-0.8B 的随机 span 甚至出现了更多离散变化。每个模型只有 32 个任务，两个修复不足以支撑稳定因果结论。

当前证据可以分成三层：

1. **隐藏状态层**：真实 Skill 与 format-control 的过程表征不同，已在前序过程轨迹实验中观察到。
2. **可操纵性层**：过程 span 替换有时能改变答案 margin 或离散预测，且模型之间响应不同。
3. **特异性层**：目标 Skill span 是否比随机 span 稳定地改变 Relevant 行为，尚未证明。

## 研究决策

下一步优先做任务留出的独立复现。只有当 Qwen3-0.6B 的目标 span 在新任务上仍然超过随机等范数对照，才继续多层、多位置或更长 span 扫描。若差异消失，应把 R52 归为小样本模型特异波动，并继续回到行为层寻找可复现的模型–Skill–Task 交互。

## 原始报告

- [R51 Qwen3.5-0.8B](ROUND51_PROCESS_REPLICATION_2026-11-08.md)
- [R52 Qwen3-0.6B](ROUND52_QWEN3_PROCESS_REPLICATION_2026-11-08.md)
- [R53 Qwen2.5-1.5B](ROUND53_QWEN25_PROCESS_REPLICATION_2026-11-08.md)
