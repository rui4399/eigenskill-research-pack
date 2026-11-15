# 未见任务交互复现实验 V2（2026-11-07）

本轮使用 3 个本地 BF16 真实预训练模型、42 个手工构造的未见任务、3 个真实 Skill 和四条件选项对数评分。这里的任务是从 Skill 规则派生的研究探针，不是外部基准。

## 规模与运行

- 模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B。
- 任务：42 个；caveman 18、artifact-template-project-tracker 12、shadcn 12。
- 条件：none、format-control、correct、wrong；每个模型 168 行，合计 504 行。
- 所有运行通过 GPU guard，BF16，无量化；最大显存峰值分别为 4582、6406、5689 MiB。

## 正确 Skill 相对格式控制的配对差异

| 模型 | Skill | n | 准确率差 | 裕量差 | 95%近似CI | 改善/退化 |
|---|---:|---:|---:|---:|---:|---:|
| qwen3_06 | artifact-template-project-tracker | 12 | +0.083 | +0.344 | [-0.291, +0.291] | 2/1 |
| qwen3_06 | caveman | 18 | +0.167 | +0.626 | [-0.177, +0.177] | 3/0 |
| qwen3_06 | shadcn | 12 | +0.000 | -0.108 | [-0.000, +0.000] | 0/0 |
| qwen25_15 | artifact-template-project-tracker | 12 | +0.167 | +0.928 | [-0.220, +0.220] | 2/0 |
| qwen25_15 | caveman | 18 | +0.278 | +0.641 | [-0.213, +0.213] | 5/0 |
| qwen25_15 | shadcn | 12 | +0.000 | +0.060 | [-0.000, +0.000] | 0/0 |
| qwen35_08 | artifact-template-project-tracker | 12 | +0.083 | +0.380 | [-0.378, +0.378] | 3/2 |
| qwen35_08 | caveman | 18 | +0.222 | +0.609 | [-0.198, +0.198] | 4/0 |
| qwen35_08 | shadcn | 12 | +0.000 | +0.061 | [-0.000, +0.000] | 0/0 |

## 解释

准确率差按同一任务的 `correct - format-control` 计算；CI 是配对二元差的正态近似，仅作筛查，不能替代更多独立任务。`wrong` 条件保留在原始 JSONL 中，用于后续区分真实 Skill 效应与一般长上下文效应。

本轮的判定标准是：只有在多个模型中方向稳定、且在未见任务上仍有配对改善时，才把组合列为复现候选。单个模型的正差异仍只是候选信号。

## 原始文件

- [合并任务](../../candidate_unseen_tasks_combined.json)
- [Qwen3-0.6B 结果](./outputs/unseen_v2_qwen3_06.jsonl)
- [Qwen2.5-1.5B 结果](./outputs/unseen_v2_qwen25_15.jsonl)
- [Qwen3.5-0.8B 结果](./outputs/unseen_v2_qwen35_08.jsonl)
- [Qwen3-0.6B guard](./outputs/unseen_v2_qwen3_06_guard.json)
- [Qwen2.5-1.5B guard](./outputs/unseen_v2_qwen25_15_guard.json)
- [Qwen3.5-0.8B guard](./outputs/unseen_v2_qwen35_08_guard.json)

## 四条件准确率（补充）

| 模型 | Skill | none | format-control | correct | wrong | correct-wrong |
|---|---:|---:|---:|---:|---:|---:|
| qwen3_06 | caveman | .167 | .167 | .333 | .333 | .000 |
| qwen3_06 | project-tracker | .250 | .250 | .333 | .250 | +.083 |
| qwen3_06 | shadcn | .167 | .167 | .167 | .167 | .000 |
| qwen25_15 | caveman | .111 | .111 | .389 | .222 | +.167 |
| qwen25_15 | project-tracker | .167 | .167 | .333 | .250 | +.083 |
| qwen25_15 | shadcn | .167 | .167 | .167 | .167 | .000 |
| qwen35_08 | caveman | .222 | .167 | .389 | .167 | +.222 |
| qwen35_08 | project-tracker | .250 | .333 | .417 | .333 | +.083 |
| qwen35_08 | shadcn | .167 | .167 | .167 | .083 | +.083 |

`correct-wrong` 用于检查“正确 Skill 的收益”是否超过另一份真实 Skill 带来的通用文本效应。caveman 在三模型上均有正的 `correct - format-control`，但 Qwen3-0.6B 的 `correct-wrong=0`，说明它更像是对这类压缩/技术指令的通用响应；Qwen2.5-1.5B 和 Qwen3.5-0.8B 的方向更支持 caveman 特异性候选。project-tracker 的跨模型收益较弱且 `correct-wrong` 一致为 +.083，仍需独立任务复验。shadcn 在本探针上没有可靠的 correct 相对 format-control 收益。

