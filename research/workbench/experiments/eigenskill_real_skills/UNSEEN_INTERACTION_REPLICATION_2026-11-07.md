# 模型 × Skill 交互候选的未见任务复验

本轮根据评审意见，停止扩大模型和 Skill 数量，先对前三个交互候选做独立任务复验：`caveman`、`artifact-template-project-tracker`、`shadcn`。

## 实验设计

- 模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B；
- 每个候选 Skill 新增 6 个任务，共 18 个未见任务；
- 条件：`none`、`format-control`、`correct`、`wrong`；
- 总记录：18 × 3 × 4 = 216；
- 模型：BF16；
- 无量化、无 LoRA、无权重修改；
- 候选答案顺序和选项评分方式固定。

任务文件：[candidate_unseen_tasks.json](../../candidate_unseen_tasks.json)

探针脚本：[candidate_unseen_probe.py](../../candidate_unseen_probe.py)

结果文件：

- [Qwen3-0.6B](./outputs/unseen_qwen3_06.jsonl)
- [Qwen2.5-1.5B](./outputs/unseen_qwen25_15.jsonl)
- [Qwen3.5-0.8B](./outputs/unseen_qwen35_08.jsonl)

## 主要结果

下表为 `correct` 相对 `format-control` 的变化。每个单元只有 6 个未见任务，数值只能作为复验信号，不能当作最终显著性结论。

| Skill | 模型 | accuracy 变化 | margin 变化 |
|---|---|---:|---:|
| caveman | Qwen3-0.6B | +0.167 | +0.898 |
| caveman | Qwen2.5-1.5B | 0.000 | +0.372 |
| caveman | Qwen3.5-0.8B | +0.167 | +0.791 |
| project-tracker | Qwen3-0.6B | -0.167 | +0.040 |
| project-tracker | Qwen2.5-1.5B | 0.000 | +0.666 |
| project-tracker | Qwen3.5-0.8B | 0.000 | +0.010 |
| shadcn | Qwen3-0.6B | 0.000 | -0.037 |
| shadcn | Qwen2.5-1.5B | 0.000 | -0.127 |
| shadcn | Qwen3.5-0.8B | 0.000 | -0.179 |

## 解释

`caveman` 是当前最有价值的候选：在 Qwen3-0.6B 和 Qwen3.5-0.8B 的未见任务上，accuracy 变化方向均为正，margin 也明显上升；Qwen2.5-1.5B 的 accuracy 没有变化，但 margin 仍然上升。它值得增加任务数量进行第二次复验。

`artifact-template-project-tracker` 的 margin 在三个模型上没有明显负向变化，但 accuracy 只在 Qwen3-0.6B 上下降，尚不足以确认稳定交互。

`shadcn` 在三个模型上的 accuracy 均未改变，margin 轻微下降。当前没有证据支持它具有稳定的模型特异适配效应。

## 限制

这轮任务由 Skill 规则构造，虽然没有复用上一轮题目措辞，但任务数量仍然很小。`caveman` 的任务属于规则遵循型文本风格判断，不能直接与项目管理或 UI 组件任务的绝对 accuracy 比较。下一轮需要为 `caveman` 增加更多不同表达场景，并加入独立人工复核的 Relevant/Irrelevant/Conflicting 标签。

## 下一步

优先扩大 `caveman` 到至少 30 个未见任务，在三个模型上复验；同时为 project-tracker 和 shadcn 各增加 12 个任务，观察当前方向是否稳定。只有候选交互在更大未见任务集上保持方向一致，才提取其隐藏状态并研究内部机制。
