# 第三十四轮：任务族留出与无关 Skill 控制

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B  
Skill：`caveman`、`artifact-template-project-tracker`、`shadcn`  
条件：`none`、`format-control`、`correct`、`wrong`、`irrelevant`  
状态：三模型 BF16 无量化运行完成；未修改权重

## 1. 实验目的

第 33 轮的行为交互结果显示，`project-tracker` 有跨模型正向信号，而 `caveman` 和 `shadcn` 有模型依赖候选。但 V3 每个模型–Skill 单元只有 14 道任务，且没有单独的无关 Skill 条件。

本轮增加两个控制：

1. 将 48 道任务分为四个任务族：`evidence`、`decision`、`workflow`、`verification`。
2. 增加 `irrelevant` 条件，用 `systematic-debugging` 作为与当前三个目标 Skill 不同的真实 Skill 文本。

每个目标 Skill 16 道题，每个任务族 4 道题。三个模型各运行 48 道题 × 5 个条件，因此共有：

\[
3\times48\times5=720
\]

条条件记录。

## 2. 数据质量修正

首轮任务文件的正确答案位置偏向 A。虽然当前评分器逐个对选项文本计算条件 log-probability，选项顺序不会改变其核心评分，但仍然把选项位置严格平衡作为正式数据版本：每个 Skill 的正确选项在 A、B、C、D 各出现 4 次，全体 48 道题各出现 12 次。

正式结果使用：

`project_tracker_round34_family_holdout_balanced.json`

未平衡版本的 720 条结果只保留为数据质量审计，不用于正式结论。平衡版三模型运行均返回码 0，未触发 GPU guard。

## 3. 正式运行记录

| 模型 | 任务数 | 条件记录 | 最大显存 | 结果 |
|---|---:|---:|---:|---|
| Qwen3-0.6B | 48 | 240 | 3513 MiB / 8151 MiB | 完成 |
| Qwen2.5-1.5B | 48 | 240 | 5172 MiB / 8151 MiB | 完成 |
| Qwen3.5-0.8B | 48 | 240 | 4846 MiB / 8151 MiB | 完成 |

Qwen3.5-0.8B 使用本地 PyTorch fallback，速度较慢，但运行结果完整，未触发超时。

## 4. 正确率

以下是平衡版任务集上的 16 题单元准确率：

| 模型 | Skill | None | Format | Correct | Wrong | Irrelevant |
|---|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | `caveman` | 62.5% | 68.8% | 81.3% | 68.8% | 56.3% |
| Qwen3-0.6B | `project-tracker` | 62.5% | 62.5% | 68.8% | 62.5% | 56.3% |
| Qwen3-0.6B | `shadcn` | 62.5% | 62.5% | 56.3% | 62.5% | 68.8% |
| Qwen2.5-1.5B | `caveman` | 56.3% | 56.3% | 50.0% | 56.3% | 56.3% |
| Qwen2.5-1.5B | `project-tracker` | 56.3% | 56.3% | 62.5% | 37.5% | 50.0% |
| Qwen2.5-1.5B | `shadcn` | 50.0% | 50.0% | 68.8% | 56.3% | 56.3% |
| Qwen3.5-0.8B | `caveman` | 43.8% | 43.8% | 50.0% | 50.0% | 50.0% |
| Qwen3.5-0.8B | `project-tracker` | 37.5% | 37.5% | 62.5% | 31.3% | 43.8% |
| Qwen3.5-0.8B | `shadcn` | 50.0% | 50.0% | 68.8% | 62.5% | 68.8% |

## 5. 主要差值

定义：

\[
G=Correct-Format
\]

\[
R=Correct-Wrong
\]

\[
U=Irrelevant-Format
\]

单位为百分点：

| Skill | 模型 | G | R | U |
|---|---|---:|---:|---:|
| `caveman` | Qwen3-0.6B | +12.5 | +12.5 | −12.5 |
| `caveman` | Qwen2.5-1.5B | −6.3 | −6.3 | 0.0 |
| `caveman` | Qwen3.5-0.8B | +6.3 | 0.0 | +6.3 |
| `project-tracker` | Qwen3-0.6B | +6.3 | +6.3 | −6.3 |
| `project-tracker` | Qwen2.5-1.5B | +6.3 | +25.0 | −6.3 |
| `project-tracker` | Qwen3.5-0.8B | +25.0 | +31.3 | +6.3 |
| `shadcn` | Qwen3-0.6B | −6.3 | −6.3 | +6.3 |
| `shadcn` | Qwen2.5-1.5B | +18.8 | +12.5 | +6.3 |
| `shadcn` | Qwen3.5-0.8B | +18.8 | +6.3 | +18.8 |

`project-tracker` 的 G 仍然在三个模型上为正，但幅度从 Qwen3-0.6B 的 +6.3 pp 到 Qwen3.5-0.8B 的 +25.0 pp。`caveman` 仍然表现出模型间方向变化，`shadcn` 在 Qwen3-0.6B 与另外两个模型之间出现方向差异。

## 6. 主效应剥离后的交互

对 G 做模型主效应和 Skill 主效应剥离后，交互残差为：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | +13.2 pp | −7.6 pp | −5.6 pp |
| `project-tracker` | −1.4 pp | −3.5 pp | +4.9 pp |
| `shadcn` | −11.8 pp | +11.1 pp | +0.7 pp |

这里仍然没有得到一个跨任务族、跨模型都稳定的特异交互。最明显的候选是 Qwen3-0.6B × `caveman` 和 Qwen2.5-1.5B × `shadcn`，但它们的任务族 bootstrap 区间分别约为：

- Qwen3-0.6B × `caveman`：95% CI [0.0, +27.1] pp。
- Qwen2.5-1.5B × `shadcn`：95% CI [0.0, +20.8] pp。

两个区间的下界接近零，且每个交互单元只有四个任务族，不能作为显著机制证据。

对 R 的残差也没有形成稳定的跨模型模式：Qwen3-0.6B × `caveman` 为 +15.3 pp，但其区间约为 [+4.2, +26.4] pp；Qwen2.5-1.5B × `caveman` 为 −9.7 pp，区间约为 [−18.1, −1.4] pp。这更像是模型在不同 Skill 文本下的行为差异候选，还不能直接解释为 Skill 适配电路。

## 7. 任务族检查

任务族级 G 变化显示，单元收益并非在四个任务族上均匀出现：

- `project-tracker` 的 Qwen3.5-0.8B 收益集中在 `workflow` 和 `verification`，分别为 +50 pp 和 +25 pp。
- Qwen3-0.6B × `caveman` 的正向变化主要出现在 `evidence` 和 `verification`。
- Qwen3-0.6B × `shadcn` 在 `evidence` 任务族为 −25 pp，其余三个任务族接近 0。
- Qwen2.5-1.5B × `caveman` 在 `evidence` 和 `workflow` 为 −25 pp，但 `decision` 为 +25 pp。

这说明“Skill 产生一个全局固定方向”的假设仍然过强。效果更可能依赖于任务族与模型当前决策边界。

## 8. 结论

本轮相对于第 33 轮提供了更严格的行为证据：

1. 在四任务族留出设计下，`project-tracker` 的正确 Skill 条件仍在三个模型上为正。
2. `caveman` 和 `shadcn` 的模型间方向差异仍然存在。
3. `irrelevant` 条件与格式控制的差异并不总是为零，说明无关真实 Skill 文本本身可能改变上下文处理。
4. 交互残差与任务族 bootstrap 仍然不足以证明稳定的模型–Skill 特异机制。
5. 任务族分解显示，效果集中在少数任务族，进一步削弱了固定 Skill 向量和直接权重编辑的合理性。

因此，本轮仍然不支持直接进行权重修改。当前更合理的对象是：

\[
(\text{Model},\text{Skill},\text{Task family})\rightarrow
\text{behavioral interaction}
\]

而不是单独寻找：

\[
\text{Skill}\rightarrow u_s
\]

## 9. 下一步

第 35 轮应该做两件事：

1. 扩展到至少 8 个任务族、每个模型–Skill 单元至少 64 道真正独立的新题，避免四族 bootstrap 仍然过少。
2. 对当前最强候选 `Qwen3-0.6B × caveman`、`Qwen2.5-1.5B × shadcn` 和共享候选 `project-tracker` 做任务族留出复验；只有候选在未见任务族上再次出现，才进入隐藏状态预测。

隐藏状态实验暂时保持后置。即使行为交互复现，也应先做逐题预测特征和任务族外验证，再做激活替换。

## 10. 可复核文件

- [平衡版任务集](../../project_tracker_round34_family_holdout_balanced.json)
- [Qwen3-0.6B 逐题结果](outputs/round34_bal_qwen3_06.jsonl)
- [Qwen2.5-1.5B 逐题结果](outputs/round34_bal_qwen25_15.jsonl)
- [Qwen3.5-0.8B 逐题结果](outputs/round34_bal_qwen35_08.jsonl)
- [完整行为分析 JSON](outputs/round34_balanced_behavior_analysis.json)
- [Qwen3-0.6B GPU guard](outputs/round34_bal_qwen3_06_guard.json)
- [Qwen2.5-1.5B GPU guard](outputs/round34_bal_qwen25_15_guard.json)
- [Qwen3.5-0.8B GPU guard](outputs/round34_bal_qwen35_08_guard.json)
