# 第二十一轮：规则 × 任务类型诊断集（2026-11-08）

本轮将任务显式分为两类：

- `uncertainty`：缺失、冲突、未确认、未知负责人、未知日期、未知证据等。
- `operations`：公式范围、验证列表、条件格式、渲染检查、依赖更新、日期转换和汇总引用等。

共 48 道任务，每类 24 道，三模型、两种等长度规则文本和四个对照条件。全部 864 条记录有效，BF16、无量化。

## 规则相对 format-only 的收益

| 模型 | 规则文本 | uncertainty | operations |
|---|---|---:|---:|
| Qwen3-0.6B | unknown-only | +.167 | 0 |
| Qwen3-0.6B | non-unknown-only | +.167 | +.083 |
| Qwen2.5-1.5B | unknown-only | +.083 | 0 |
| Qwen2.5-1.5B | non-unknown-only | 0 | +.250 |
| Qwen3.5-0.8B | unknown-only | +.250 | +.083 |
| Qwen3.5-0.8B | non-unknown-only | +.083 | +.167 |

## 结果

出现了预期的部分选择性：`unknown-only` 在三模型的不确定性任务上都产生正收益，而 Qwen2.5-1.5B 上对操作任务没有收益；`non-unknown-only` 在三个模型的操作任务上均产生正收益，且 Qwen2.5-1.5B 的增益达到 +.250。

选择性仍不完全：Qwen3-0.6B 的两种规则文本在不确定性任务上表现相同，Qwen3.5-0.8B 的 unknown-only 在操作任务上仍有 +.083。因此当前证据支持“规则与任务类型存在交互”，但还不能把两个规则文本当成纯粹、互不重叠的机制。

## 反思

相比 V20 的整套任务平均差异，本轮把规则收益定位到了任务类别：不确定性规则主要在缺失与冲突任务上起作用，操作规则主要在公式、验证、依赖和汇总任务上起作用。这个结果已经足够支持下一阶段逐题隐藏状态分析，但隐藏状态模型必须以任务类别和规则版本作为条件，不能只比较一个 Skill 平均方向。

下一步在 Qwen3-0.6B 上提取四层组的隐藏状态，记录每道题、每个任务类别、每个规则版本的最后 token 和选项位置表征；用独立任务划分预测 `rules − format-only` 的逐题改善，并与输入长度、初始 margin 和类别标签基线比较。只有预测能跨任务留出集泛化，才进行激活替换。

## 原始文件

- [诊断任务](../../project_tracker_v21_diagnostic_tasks.json)
- [聚合结果](./outputs/diagnostic_v21_aggregate.json)
- [unknown-only 结果](./outputs/diag_unknown_only_qwen3_06.jsonl)
- [non-unknown-only 结果](./outputs/diag_non_unknown_only_qwen3_06.jsonl)
