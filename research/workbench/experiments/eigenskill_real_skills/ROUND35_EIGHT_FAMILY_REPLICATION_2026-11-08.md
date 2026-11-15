# 第三十五轮：八任务族模型 × Skill 复验

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B  
Skill：`caveman`、`artifact-template-project-tracker`、`shadcn`  
条件：`none`、`format-control`、`correct`、`wrong`、`irrelevant`  
状态：三模型 BF16 无量化运行完成；未修改权重

## 1. 实验目的

第 34 轮在四个任务族上观察到若干候选交互，但每个模型–Skill 单元仍只有四个任务族。第 35 轮增加到八个任务族，并把每个 Skill 的任务数提高到 24：

- `evidence`
- `decision`
- `workflow`
- `verification`
- `transfer`
- `conflict`
- `boundary`
- `composition`

每个 Skill 在每个任务族中有 3 道题，三个模型分别运行 72 道题 × 5 个条件：

\[
3\times72\times5=1080
\]

正式任务集的正确选项位置在每个 Skill 内平衡为 A/B/C/D 各 6 次。

## 2. 运行记录

| 模型 | 任务数 | 条件记录 | 最大显存 | 状态 |
|---|---:|---:|---:|---|
| Qwen3-0.6B | 72 | 360 | 3503 MiB / 8151 MiB | 完成 |
| Qwen2.5-1.5B | 72 | 360 | 5522 MiB / 8151 MiB | 完成 |
| Qwen3.5-0.8B | 72 | 360 | 4618 MiB / 8151 MiB | 完成 |

三次运行均返回码 0，没有触发显存 guard 或超时。

## 3. 单元准确率

| 模型 | Skill | Format | Correct | Wrong | Irrelevant |
|---|---|---:|---:|---:|---:|
| Qwen3-0.6B | `caveman` | 66.7% | 62.5% | 62.5% | 58.3% |
| Qwen3-0.6B | `project-tracker` | 58.3% | 58.3% | 54.2% | 50.0% |
| Qwen3-0.6B | `shadcn` | 37.5% | 41.7% | 29.2% | 33.3% |
| Qwen2.5-1.5B | `caveman` | 45.8% | 54.2% | 50.0% | 45.8% |
| Qwen2.5-1.5B | `project-tracker` | 45.8% | 62.5% | 45.8% | 50.0% |
| Qwen2.5-1.5B | `shadcn` | 33.3% | 37.5% | 33.3% | 37.5% |
| Qwen3.5-0.8B | `caveman` | 33.3% | 37.5% | 37.5% | 37.5% |
| Qwen3.5-0.8B | `project-tracker` | 41.7% | 50.0% | 45.8% | 45.8% |
| Qwen3.5-0.8B | `shadcn` | 25.0% | 33.3% | 33.3% | 37.5% |

## 4. 主要差值

定义：

\[
G=Correct-Format,
\qquad R=Correct-Wrong,
\qquad U=Irrelevant-Format
\]

单位为百分点：

| Skill | 模型 | G | R | U |
|---|---|---:|---:|---:|
| `caveman` | Qwen3-0.6B | −4.2 | 0.0 | −8.3 |
| `caveman` | Qwen2.5-1.5B | +8.3 | +4.2 | 0.0 |
| `caveman` | Qwen3.5-0.8B | +4.2 | 0.0 | +4.2 |
| `project-tracker` | Qwen3-0.6B | 0.0 | +4.2 | −8.3 |
| `project-tracker` | Qwen2.5-1.5B | +16.7 | +16.7 | +4.2 |
| `project-tracker` | Qwen3.5-0.8B | +8.3 | +4.2 | 0.0 |
| `shadcn` | Qwen3-0.6B | +4.2 | +12.5 | −4.2 |
| `shadcn` | Qwen2.5-1.5B | +4.2 | +4.2 | +4.2 |
| `shadcn` | Qwen3.5-0.8B | +8.3 | 0.0 | +12.5 |

与第 34 轮相比，正向信号整体减弱：

- `project-tracker` 不再是三个模型都显著受益；Qwen3-0.6B 的 (G=0)。
- `caveman` 的 Qwen3-0.6B 结果从第 34 轮的正向变为 −4.2 pp。
- `shadcn` 的模型差异仍在，但收益幅度较小。
- `irrelevant` 条件的变化方向也不统一，说明 Skill 文本影响包含上下文干扰成分。

## 5. 主效应剥离后的交互

对 (G) 去掉模型主效应和 Skill 主效应后的残差：

| Skill | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| `caveman` | −1.4 pp | +1.4 pp | 0.0 pp |
| `project-tracker` | −2.8 pp | +4.2 pp | −1.4 pp |
| `shadcn` | +4.2 pp | −5.6 pp | +1.4 pp |

残差量级已经明显小于第 34 轮候选的表观差异。八任务族 bootstrap 的主要结果：

- Qwen2.5-1.5B × `project-tracker`：95% CI 约 [−5.6, +13.4] pp。
- Qwen3-0.6B × `shadcn`：95% CI 约 [−0.9, +9.3] pp。
- Qwen2.5-1.5B × `shadcn`：95% CI 约 [−11.6, −0.5] pp。
- 其余组合的区间也大多跨过零。

即使 Qwen2.5-1.5B × `shadcn` 的区间在当前重采样中偏负，这也不能被解释为稳定负向机制。每个模型–Skill 单元只有八个任务族，且题目是受控研究探针。

## 6. 任务族稳定性

八个任务族没有给出一致的全局方向。典型情况：

- Qwen2.5-1.5B × `project-tracker` 的 (G) 在 `decision` 族约为 +33.3 pp，但在其他多个任务族接近 0。
- Qwen3.5-0.8B × `shadcn` 的 (G) 在 `workflow` 族约为 +66.7 pp，但其余族并不一致。
- Qwen3-0.6B × `caveman` 在 `evidence` 族偏正，在 `decision` 族偏负。
- Qwen3-0.6B × `shadcn` 在 `composition` 族偏负，在 `decision` 族偏正。

这些差异说明当前行为变化更接近任务族和选项边界的局部效应，而不是跨任务族的固定 Skill 方向。

## 7. 对 EigenSkill 假设的更新

第 34 轮提出的候选模型–Skill 交互，在新增四个任务族后没有稳定复现。现阶段最合理的解释是：

1. Skill 文本能够改变模型对某些受控任务的选项评分。
2. 这种变化依赖模型、任务族和当前问题的决策边界。
3. 正确 Skill 的平均收益不等于一个可以直接提取的全局能力方向。
4. 错误和无关 Skill 也会改变上下文，必须作为独立条件建模。
5. 当前还没有足够稳定的行为对象供激活替换或权重编辑解释。

因此，固定方向模型：

\[
\text{Skill}\rightarrow u_s
\]

目前不适合继续作为主要机制假设。更符合数据的对象是：

\[
\boxed{
(\text{Model},\text{Skill},\text{Task family},\text{input})
\rightarrow \text{decision-boundary change}
}
\]

## 8. 下一步与停止条件

第 35 轮已经完成了当前候选的行为复验，结果不支持直接进入隐藏状态机制分析。下一步不应继续对同一三 Skill 无限扩充题目，而应先做一次预注册式的外部化复验：

1. 使用任务族完全不同的题目来源，避免继续使用当前人工探针模板。
2. 保留三个模型和五个条件。
3. 预先指定主指标为 (G) 和主效应剥离后的交互残差。
4. 预先指定至少 8 个全新任务族，每个单元至少 16 道题。
5. 如果交互在外部化任务族仍然复现，再提取逐题隐藏状态，预测“哪一道题会受益”，而不是提取平均 Skill 方向。
6. 如果外部化复验仍然消失，应把 Skill 影响解释为任务依赖的上下文效应，并结束当前权重编辑线。

当前不进入权重修改，也不进行新的激活替换。原因是行为层候选尚未满足跨任务族复现门槛；继续做内部干预会再次面临“隐藏状态差异稳定但功能含义不明”的问题。

## 9. 可复核文件

- [第 35 轮平衡任务集](../../project_tracker_round35_8family_balanced.json)
- [Qwen3-0.6B 逐题结果](outputs/round35_qwen3_06.jsonl)
- [Qwen2.5-1.5B 逐题结果](outputs/round35_qwen25_15.jsonl)
- [Qwen3.5-0.8B 逐题结果](outputs/round35_qwen35_08.jsonl)
- [第 35 轮完整分析 JSON](outputs/round35_behavior_analysis.json)
- [Qwen3-0.6B GPU guard](outputs/round35_qwen3_06_guard.json)
- [Qwen2.5-1.5B GPU guard](outputs/round35_qwen25_15_guard.json)
- [Qwen3.5-0.8B GPU guard](outputs/round35_qwen35_08_guard.json)
