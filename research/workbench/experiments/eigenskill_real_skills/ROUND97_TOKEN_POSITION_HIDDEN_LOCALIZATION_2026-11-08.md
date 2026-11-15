# ROUND97：短规则的 token 位置级隐藏状态定位

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct，BF16，无量化，无训练，无权重修改  
任务：ROUND81 的 24 个全新任务对、96 道 Relevant 任务  
条件：`format-control` 与 `rules-only`

## 1. 实验目的

ROUND93 的 pooled hidden state 任务对留一预测没有超过置换基线，ROUND95 的问题末 token 激活替换也没有显示规则方向相对随机方向的清晰选择性。本轮把隐藏状态按 token 位置拆开，比较三个位置：

- `reference_end`：规则或格式参考文本的末 token；
- `question_end`：问题末 token；
- `options_start`：选项区域起点。

每个条件记录 25 层状态，共得到 192 组条件状态和 576 条位置元数据。所有状态由真实 BF16 模型前向计算得到，保存时转为 float32 供离线分析。

## 2. 分析方法

对每个位置、每一层构造任务对级特征：

- rules 与 format 状态的余弦；
- 两者差分范数；
- format 条件 margin；
- rules 条件 margin。

目标仍是每个任务对中 `rules-only` 相对 `format-control` 的正确率差。采用任务对留一 ridge 预测，层数和位置均在同一数据上搜索，再用 2000 次任务对标签置换计算跨层最大绝对相关的校正 p 值。

## 3. 结果

| 位置 | 跨层最大绝对相关 | 最大层置换 p 值 |
|---|---:|---:|
| reference_end | 0.223 | 0.661 |
| question_end | 0.361 | 0.712 |
| options_start | 0.363 | 0.719 |

三个位置均没有超过置换分布。`question_end` 和 `options_start` 的未经校正相关略高于 `reference_end`，但在 25 层搜索后仍不足以成为稳定预测信号。

## 4. 研究结论

把单点从问题末端扩展到规则末端和选项区域，仍然没有发现能够在任务对留出条件下稳定预测规则收益的固定隐藏特征。结合前两轮：

1. Qwen2.5 的短规则行为收益在独立任务上重复出现；
2. 三模型的规则状态与格式状态整体高度相似；
3. 全局 pooled hidden state 不能稳定预测逐题收益；
4. 三个候选 token 位置也不能稳定预测逐题收益；
5. 第 11 层问题末 token 的规则替换只比等范数随机方向高约 1 pp。

当前更合理的工作假设是：规则效果依赖多个 token、多个层和当前答案边界共同形成的过程性计算，或依赖规则内容对注意力路由的改变，而不是某个可直接搬运的静态方向。

## 5. 下一步实验

下一轮改做规则成分层面的行为因果筛选，暂时不再扩大隐藏状态位置搜索：

1. 将短规则拆成“收集证据”“复现问题”“追踪最近变化”“提出单一假设”“最小修改测试”“验证结果”六个成分；
2. 逐个删除一个成分，并保持其余文本、顺序和长度尽量不变；
3. 增加语义保持改写和无规则结构控制；
4. 在 Qwen2.5、Qwen3、Qwen3.5 的 ROUND81 任务池上比较；
5. 只有行为上定位到稳定成分后，再对该成分做 token 级注意力和激活干预。

这一步会把内部解释的目标从“哪个向量代表 Skill”改成“哪条可执行规则改变了模型的决策过程”。

## 6. 可复核文件

- 采集脚本：[round96_token_position_hidden.py](../round96_token_position_hidden.py)
- 分析脚本：[analyze_round96_token_position.py](../analyze_round96_token_position.py)
- 隐藏状态：[round96_qwen25_token_position_hidden.hidden.pt](outputs/round96_qwen25_token_position_hidden.hidden.pt)
- 位置元数据：[round96_qwen25_token_position_hidden.metadata.jsonl](outputs/round96_qwen25_token_position_hidden.metadata.jsonl)
- 分析结果：[round96_qwen25_token_position_analysis.json](outputs/round96_qwen25_token_position_analysis.json)
- GPU guard：[round96_qwen25_token_position_hidden_guard.json](outputs/round96_qwen25_token_position_hidden_guard.json)
