# 三模型完整输入行为矩阵：实际结果与边界

日期：2026-11-09。660 条已审计记录；每模型 22 个公开开发任务 × 10 条件。BF16，无量化、训练或权重修改。

## 成功数（每格分母 22）

|条件|SmolLM2-1.7B|Qwen2.5-1.5B|Qwen3-0.6B|
|---|---:|---:|---:|
|None|0|1|1|
|Format|0|2|1|
|systematic-debugging|0|2|0|
|verification-before-completion|0|2|1|
|property-based-testing|1|2|1|
|mcp-builder|1|3|1|

## 相对 Format 的逐题配对收益

|模型|Skill|改善/退步|净收益 pp|任务 Bootstrap 95% 区间 pp|
|---|---|---:|---:|---|
|SmolLM2-1.7B-Instruct|systematic-debugging|0/0|+0.00|[0.00, 0.00]|
|SmolLM2-1.7B-Instruct|verification-before-completion|0/0|+0.00|[0.00, 0.00]|
|SmolLM2-1.7B-Instruct|property-based-testing|1/0|+4.55|[0.00, 13.64]|
|SmolLM2-1.7B-Instruct|mcp-builder|1/0|+4.55|[0.00, 13.64]|
|Qwen2.5-1.5B-Instruct|systematic-debugging|1/1|+0.00|[-13.64, 13.64]|
|Qwen2.5-1.5B-Instruct|verification-before-completion|0/0|+0.00|[0.00, 0.00]|
|Qwen2.5-1.5B-Instruct|property-based-testing|2/2|+0.00|[-18.18, 18.18]|
|Qwen2.5-1.5B-Instruct|mcp-builder|2/1|+4.55|[-9.09, 18.18]|
|Qwen3-0.6B|systematic-debugging|0/1|-4.55|[-13.64, 0.00]|
|Qwen3-0.6B|verification-before-completion|0/0|+0.00|[0.00, 0.00]|
|Qwen3-0.6B|property-based-testing|1/1|+0.00|[-13.64, 13.64]|
|Qwen3-0.6B|mcp-builder|0/0|+0.00|[0.00, 0.00]|

## 去除模型与 Skill 主效应后的交互

三个对照定义（None、Format、各自结构控制）的全部 36 个交互单元区间都包含零。加入第三模型后，仍未获得稳定的模型–Skill 特异交互证据。

使用相同任务索引对全部模型与条件联合重采样 10000 次，种子 206。这里只按任务重采样；尚未独立审定的语义家族可能相关，因此不能视作已完成场景簇稳健性检验。多重探索比较也没有转化为确证性检验。

三模型双中心化交互矩阵秩上界为 2，是矩阵大小带来的约束，不能解释为发现两个潜在能力维度。

## 关键限制与下一步

整体成功率极低，存在明显地板效应。Qwen3 的 Format 有 22/22 可执行输出但只有 1/22 功能成功；Debugging 为 6/22 可执行、0/22 功能成功。必须区分输出遵循、可执行性与功能正确性，不能据此归因为 Skill 语义损害或模型完全没有能力。

零宽 Bootstrap 区间仅反映样本内没有差异，不证明总体效应为零。四种 Skills 的适用性尚无独立评审，不能将跨领域条件直接命名为 Wrong。结构控制未做到 token 长度匹配，故不能隔离纯语义效应。

这些是已公开的开发任务，不是独立未见测试。继续完成固定队列，补齐适用性审查与任务家族分组，再决定是否需要另行冻结更有区分度的开发协议。当前运行协议不因中途结果而改动。

## 可追溯统计文件

outputs/round206_SmolLM2-1.7B-Instruct__Qwen2.5-1.5B-Instruct__Qwen3-0.6B_cross_model_controls.json
