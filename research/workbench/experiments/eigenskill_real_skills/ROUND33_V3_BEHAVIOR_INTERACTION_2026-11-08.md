# 第三十三轮：V3 模型 × Skill 行为交互分析

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B   
数据：V3 未见任务复现实验的逐题 JSONL 结果  
状态：行为层分析，不涉及隐藏状态替换、量化或权重修改

## 1. 本轮目的

上一轮的激活替换扫描没有发现三个模型共享的 Skill 特异因果层，也没有发现稳定的相对深度。当前更需要先确认行为层是否存在可复验的模型–Skill 交互，再决定是否值得重新进入内部表征分析。

本轮使用已有 V3 数据，不重新运行模型。三个模型各有 3 个真实 Skill、42 个任务和 4 个条件，因此共有 504 条条件记录。Skill 名称已经从哈希报告恢复为：

- `caveman`
- `artifact-template-project-tracker`
- `shadcn`

每个 Skill 有 14 个任务；每个模型–Skill 单元包含 14 个任务的 `none`、`format-control`、`correct`、`wrong` 条件。

## 2. 分析量

对每个模型 (m)、Skill (s) 和任务 (i)，先计算正确性差值：

\[
G_{m,s,i}=y_{m,s,i,correct}-y_{m,s,i,format}
\]

\[
R_{m,s,i}=y_{m,s,i,correct}-y_{m,s,i,wrong}
\]

其中 (G) 衡量正确 Skill 相对格式控制的变化，(R) 衡量正确 Skill 相对错误 Skill 的变化。两者回答的问题不同：如果错误 Skill 本身会干扰模型，(R) 可能把“正确 Skill 的收益”和“错误 Skill 的损害”叠加起来。

为了排除模型普遍容易受益、某个 Skill 普遍容易生效等加性因素，对每一个单元计算二向主效应剥离后的交互残差：

\[
I_{m,s}=A_{m,s}-\bar A_{m,\cdot}-\bar A_{\cdot,s}+\bar A_{\cdot,\cdot}
\]

这里的 (A) 是某个单元的平均 (G) 或平均 (R)。残差表示该模型与该 Skill 的组合相对于加性模型多出来的部分。

置信区间使用任务 ID 级别的 10,000 次有放回 bootstrap。由于每个单元只有 14 个任务，区间主要用于显示当前证据的精度，不作为未经校正的显著性结论。

## 3. 相对格式控制的收益 (G=correct-format)

单元平均值：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | +11.1 pp | -5.6 pp | +5.6 pp |
| `artifact-template-project-tracker` | +8.3 pp | +16.7 pp | +25.0 pp |
| `shadcn` | 0.0 pp | +25.0 pp | +8.3 pp |

`artifact-template-project-tracker` 在三个模型上都为正，这是当前最稳定的共享收益候选。但它的任务数仍然很少，不能直接外推到开放场景。

二向主效应剥离后的交互残差如下：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | +11.4 pp | -10.8 pp | -0.6 pp |
| `artifact-template-project-tracker` | -4.3 pp | -1.5 pp | +5.9 pp |
| `shadcn` | -7.1 pp | +12.3 pp | -5.2 pp |

这些数值确实呈现出两个候选交互：Qwen3-0.6B × `caveman` 偏正，Qwen2.5-1.5B × `shadcn` 偏正；但 bootstrap 区间都很宽。例如：

- Qwen3-0.6B × `caveman`：95% CI 约为 [0.0, +23.5] pp。
- Qwen2.5-1.5B × `shadcn`：95% CI 约为 [-3.4, +29.3] pp。
- Qwen2.5-1.5B × `caveman`：95% CI 约为 [-24.1, +2.5] pp。

除 Qwen3-0.6B × `caveman` 外，候选组合的区间普遍跨过零；而该组合的下界也只是接近零，尚不足以支持稳定的特异机制。

## 4. 正确 Skill 相对错误 Skill 的差异 (R=correct-wrong)

单元平均值：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | +11.1 pp | -5.6 pp | 0.0 pp |
| `artifact-template-project-tracker` | +16.7 pp | +25.0 pp | +33.3 pp |
| `shadcn` | -8.3 pp | +8.3 pp | +8.3 pp |

`project-tracker` 在 (R) 指标下仍然是三个模型都为正的 Skill。不过，这个指标不能单独解释为正确 Skill 的能力增益，因为错误 Skill 可能同时造成了额外退化。

对应的交互残差为：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | +12.7 pp | -6.8 pp | -5.9 pp |
| `artifact-template-project-tracker` | -4.9 pp | +0.6 pp | +4.3 pp |
| `shadcn` | -7.7 pp | +6.2 pp | +1.5 pp |

这进一步说明：`project-tracker` 的主要信号更像跨模型共享收益，而不是明显的模型–Skill 特异交互；`caveman` 和 `shadcn` 的模型差异仍然存在，但当前样本不足以区分稳定适配与任务抽样波动。

## 5. 这轮结果支持和不支持什么

### 支持的判断

1. 真实 Skill 文本可以改变受控任务上的逐题行为。
2. `artifact-template-project-tracker` 在当前 V3 任务集上表现出跨三个模型的正向信号。
3. `caveman` 和 `shadcn` 出现了模型间收益方向或幅度差异，值得作为交互候选继续复验。
4. `correct-format` 与 `correct-wrong` 给出的结论不完全相同，说明错误 Skill 条件必须保留，不能只报告一个差值。

### 尚未支持的判断

1. 尚未证明存在统计稳定的模型–Skill 特异交互。
2. 尚未证明这些差异来自模型权重中的专属功能结构。
3. 尚未证明 `project-tracker` 的收益能泛化到真实外部任务。
4. 尚未获得进入权重编辑或激活替换的因果目标。

V3 任务是根据 Skill 规则设计的受控研究探针，并不是独立的通用基准。每个 Skill 只有 14 个任务，且任务之间可能共享构造模板，因此当前 bootstrap 区间仍然可能低估任务生成过程带来的不确定性。

## 6. 下一步

下一轮应该回到行为层做更严格的留出复验，而不是继续扩大激活扫描：

1. 保留 `project-tracker`、`caveman`、`shadcn` 三个 Skill，统一重新设计至少 4 个互不重叠的任务族。
2. 每个 Skill 采用任务族留出，而不是只在题目层面随机抽样；目标是每个模型–Skill 单元至少有 48 个新任务。
3. 每个任务保留 `format-control`、`correct`、`wrong`，并增加 `irrelevant` 或无关 Skill 条件，区分利用规则与抵抗干扰。
4. 预注册主要比较：(G)、(R)、模型 × Skill 交互残差和任务族级 bootstrap 区间。
5. 只有当至少一个特异候选在未见任务族上复现，再回到隐藏状态预测；激活替换应继续后置。

当前最稳妥的研究表述是：

> V3 在受控未见任务上复现了 Skill 影响行为的现象，并发现了跨模型共享收益和模型依赖差异的候选模式；但任务族数量和每格样本量仍不足以证明稳定的模型–Skill 特异交互，更不足以支持神经机制或权重编辑结论。

## 7. 可复核文件

- 逐题结果：`outputs/unseen_v3_qwen3_06.jsonl`、`outputs/unseen_v3_qwen25_15.jsonl`、`outputs/unseen_v3_qwen35_08.jsonl`
- 分析结果：`outputs/round33_v3_interaction_analysis.json`
- 上一轮激活替换结果：`ROUND32_RELATIVE_DEPTH_PATCH_SCAN_2026-11-08.md`
