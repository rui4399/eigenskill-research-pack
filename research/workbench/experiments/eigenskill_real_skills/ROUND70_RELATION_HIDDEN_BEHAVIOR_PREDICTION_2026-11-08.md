# 第70轮：关系分层的 hidden-state 行为解释力探索

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：R48 新任务的 96 个排列任务，Relevant、Irrelevant、Conflicting 各 32 个排列  
条件：`format-control`、`rules-only`、`structure-control`

## 1. 实验目的

第68轮确认短规则摘要在三个模型上都比结构控制更接近格式控制，但这仍然只是条件均值比较。第70轮进一步把 hidden-state 读数与逐题行为变化配对，检查以下量能否预测规则摘要相对格式控制的正确性变化：

\[
\Delta y_i = y_i(\mathrm{rules\text{-}only})-y_i(\mathrm{format})
\]

使用的探索性特征包括：

- `rules-only` 与格式状态的余弦；
- 规则状态相对格式状态的 L2 变化范数；
- 结构控制与格式状态的余弦。

分析单位是排列任务，关系层分别计算。该轮没有进行激活替换。

## 2. 采集规模

- 96 个任务排列；
- 3 个条件；
- 288 组隐藏状态；
- embedding 输出至第24层；
- GPU guard 通过，峰值显存约 2415 MiB / 8151 MiB。

## 3. 第11层结果

| 关系 | rules 相对 format 的准确率变化 | rules 余弦与准确率变化相关 | rules 范数与准确率变化相关 | structure 余弦与其准确率变化相关 |
|---|---:|---:|---:|---:|
| Relevant | 0.0 pp | 无法计算 | 无法计算 | +0.158 |
| Irrelevant | −6.25 pp | −0.446 | +0.463 | −0.001 |
| Conflicting | +3.125 pp | +0.348 | −0.379 | −0.030 |

Relevant 层无法计算规则特征与行为变化的相关性，是因为这 32 个排列任务中 `rules-only` 和格式控制的正确性完全相同，没有逐题标签变化可供预测。

## 4. 全层扫描

在有非零行为变化的两个关系层中，规则余弦与行为变化的最大绝对相关出现在：

- Irrelevant：第11层，相关 −0.446；
- Conflicting：第10层，相关 +0.366。

这两个方向不一致，也没有在 Relevant 层形成可检验的正向预测。因此不能把它们解释为 Skill-specific 特征。它们更可能是小样本、排列任务、条件评分噪声和关系层差异共同造成的探索性相关。

## 5. 当前结论

### 得到的证据

1. 短规则摘要在 Relevant 任务上保持了高行为准确率，但当前任务池没有产生足够的逐题行为差异，因此不能用这一批数据证明 hidden state 预测能力。
2. 在 Irrelevant 和 Conflicting 任务上确实出现了行为变化，但 hidden-state 与变化的相关方向不一致。
3. 没有出现一个跨关系稳定、可解释为规则适配性的层或方向。

### 不能声称的结果

- 不能说已经找到规则摘要的因果神经特征；
- 不能把第11层 Irrelevant 的 −0.446 相关当作机制证据；
- 不能用本轮结果支持静态权重编辑；
- 不能因为 Relevant 层规则条件正确率高，就说 hidden state 已经解释了行为改善。

## 6. 对实验设计的修正

当前 Relevant 任务太容易：格式控制已经达到 96.9%，导致规则摘要没有足够的错误修复空间。下一轮需要增加难度并保留独立留出：

1. 重新构造中等难度的 Relevant 任务，使格式条件保持在约 50%–80% 区间；
2. 保持相同的规则摘要、结构控制和格式控制；
3. 预先固定训练/留出任务划分；
4. 用 hidden-state 特征预测逐题修复与退化；
5. 用置换检验和任务对 bootstrap 校正多层扫描。

只有在较难 Relevant 任务上出现可复现的留出预测，并且 Irrelevant/Conflicting 不出现同样信号，才进入多 token 激活干预。

## 7. 可复核文件

- hidden 状态：[round69_qwen35_all_rules_hidden.hidden.pt](outputs/round69_qwen35_all_rules_hidden.hidden.pt)
- 元数据：[round69_qwen35_all_rules_hidden.metadata.jsonl](outputs/round69_qwen35_all_rules_hidden.metadata.jsonl)
- 分析：[round69_qwen35_relation_hidden_analysis.json](outputs/round69_qwen35_relation_hidden_analysis.json)
- 采集脚本：[round65_rules_hidden.py](../../round65_rules_hidden.py)
- 分析脚本：[analyze_round69_relation_hidden.py](../../analyze_round69_relation_hidden.py)
- GPU guard：`outputs/round69_qwen35_all_rules_hidden_guard.json`
