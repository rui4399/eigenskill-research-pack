# 第十七轮：project-tracker 跨任务与规则消融实验（2026-11-07）

本轮使用 48 个全新 project-tracker 任务，三种本地 BF16 无量化预训练模型，六个条件。任务包含项目状态、负责人缺失、日期冲突、公式扩展、验证证据、模板结构、条件格式和渲染检查等场景。它们是受控研究探针，不是外部基准。

## 条件

- none：无 Skill。
- format-control：只有统一作答格式提示。
- original：完整真实 `artifact-template-project-tracker/SKILL.md`。
- rules：从原始 Skill 提取的具体工作规则。
- format-only：保留标题、段落、清单和篇幅感，但删除具体操作规则。
- wrong：真实 `caveman` Skill，作为错误 Skill 干扰对照。

所有模型最终均使用 `max_length=384`，避免上下文长度成为模型差异混淆。

## 结果

| 模型 | none | format | original | rules | format-only | wrong | rules-format | original-format | rules-wrong |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 0.167 | 0.167 | 0.417 | 0.417 | 0.167 | 0.333 | +0.250 | +0.250 | +0.083 |
| Qwen2.5-1.5B | 0.250 | 0.167 | 0.333 | 0.417 | 0.250 | 0.375 | +0.250 | +0.167 | +0.042 |
| Qwen3.5-0.8B | 0.083 | 0.083 | 0.167 | 0.333 | 0.083 | 0.333 | +0.250 | +0.083 | +0.000 |

## 结果解释

规则版相对格式版在三个模型上都为正，说明本轮数据支持“具体项目跟踪规则比单纯篇幅和结构提示更有用”的方向性证据。原始版与规则版并不完全相同，说明完整 Skill 中的模板语境、措辞和其他内容仍可能参与效果。

这个消融结果仍不能单独证明因果机制：四十八个题目共享若干任务模板，且评测是选项对数评分。下一步需要把任务按场景分层做置信区间，并用新的任务模板验证规则版优势是否保持。

## 原始结果

- [48 个任务](../../project_tracker_v17_tasks.json)
- [规则版 Skill](./skill_variants/project_tracker_rules.md)
- [格式版 Skill](./skill_variants/project_tracker_format_only.md)

## 场景族级 bootstrap

为了避免把每个问题的四个选项位置变体当成四个独立样本，本分析按 12 个基础场景族聚合，每个模型对 12 个场景族做 20,000 次配对 bootstrap。

| 模型 | 指标 | 点估计 | 95% bootstrap CI | 正向场景族/负向场景族 |
|---|---|---:|---:|---:|
| Qwen3-0.6B | rules − format-only | +.250 | [0, .500] | 3/0 |
| Qwen2.5-1.5B | rules − format-only | +.167 | [0, .417] | 2/0 |
| Qwen3.5-0.8B | rules − format-only | +.250 | [0, .500] | 3/0 |
| Qwen3-0.6B | rules − format-control | +.250 | [0, .500] | 3/0 |
| Qwen2.5-1.5B | rules − format-control | +.250 | [0, .500] | 3/0 |
| Qwen3.5-0.8B | rules − format-control | +.250 | [0, .500] | 3/0 |

结果的方向在三个模型上保持一致，但置信区间都包含 0，且多数场景族没有差异。当前证据支持“规则版可能有帮助”的候选假设，不支持“已经达到统计稳定显著”的结论。`rules − wrong` 的区间更宽，并跨过 0，说明错误 Skill 干扰和正确规则收益仍需分离。

bootstrap 原始数据：[project_tracker_v17_bootstrap.json](./outputs/project_tracker_v17_bootstrap.json)。
