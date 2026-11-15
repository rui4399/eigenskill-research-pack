# 未见任务交互复现实验 V3（2026-11-07）

本轮使用独立于 V2 的 42 个任务，覆盖三个本地 BF16 无量化模型、三个真实 Skill 和四个条件。任务由真实 Skill 的操作规则派生，其中 shadcn 任务改为前端工程判断题。它们是研究探针，不是外部基准。

## 运行规模

- Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B。
- 每个模型 42 个任务 × 4 条件 = 168 行，合计 504 行。
- caveman 18 题、artifact-template-project-tracker 12 题、shadcn 12 题。
- 三次 GPU guard 均通过；峰值显存：Qwen3-0.6B 3971 MiB，Qwen2.5-1.5B 5878 MiB，Qwen3.5-0.8B 5598 MiB。

## 准确率

| 模型 | Skill | none | format-control | correct | wrong | correct-format | correct-wrong |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | caveman | .667 | .722 | .833 | .722 | +.111 | +.111 |
| Qwen3-0.6B | project-tracker | .667 | .667 | .750 | .583 | +.083 | +.167 |
| Qwen3-0.6B | shadcn | .500 | .500 | .500 | .583 | .000 | -.083 |
| Qwen2.5-1.5B | caveman | .611 | .611 | .556 | .611 | -.056 | -.056 |
| Qwen2.5-1.5B | project-tracker | .500 | .500 | .667 | .417 | +.167 | +.250 |
| Qwen2.5-1.5B | shadcn | .333 | .333 | .583 | .500 | +.250 | +.083 |
| Qwen3.5-0.8B | caveman | .500 | .500 | .556 | .556 | +.056 | .000 |
| Qwen3.5-0.8B | project-tracker | .417 | .417 | .667 | .333 | +.250 | +.333 |
| Qwen3.5-0.8B | shadcn | .583 | .583 | .667 | .583 | +.083 | +.083 |

## 判断

V3 没有重复 V2 的简单结论。`project-tracker` 在三个模型上均为正的 `correct-format`，且 `correct-wrong` 也均为正，是目前最稳定的跨模型候选。

`caveman` 在 V3 出现模型依赖：Qwen3-0.6B 和 Qwen3.5-0.8B 为正，Qwen2.5-1.5B 为负；这说明 V2 中的跨模型正收益不能直接概括为稳定的模型无关规律。它仍可能是模型 × 任务分布交互。

`shadcn` 在改成前端工程题后，Qwen2.5-1.5B 和 Qwen3.5-0.8B 出现正收益，Qwen3-0.6B 没有收益。相比 V2，这支持“原先探针不适合 shadcn”这一解释，也提示 shadcn 的适配性可能依赖模型规模或代码训练分布。

当前最值得进入下一阶段内部表征分析的是 `project-tracker`，因为它在 V2、V3 和三个模型上的方向都一致。`caveman` 与 `shadcn` 应继续保留为模型依赖的对照，不应合并成单一 Skill 方向。

## 原始文件

- [V3 任务](../../candidate_unseen_tasks_v3.json)
- [Qwen3-0.6B](./outputs/unseen_v3_qwen3_06.jsonl)
- [Qwen2.5-1.5B](./outputs/unseen_v3_qwen25_15.jsonl)
- [Qwen3.5-0.8B](./outputs/unseen_v3_qwen35_08.jsonl)
- [Qwen3-0.6B guard](./outputs/unseen_v3_qwen3_06_guard.json)
- [Qwen2.5-1.5B guard](./outputs/unseen_v3_qwen25_15_guard.json)
- [Qwen3.5-0.8B guard](./outputs/unseen_v3_qwen35_08_guard.json)
