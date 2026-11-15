# R206：两个完整审计模型的真实跨模型控制分析

## 结论与证据等级

SmolLM2-1.7B-Instruct、Qwen2.5-1.5B-Instruct 各完成22个公开开发语义任务、10条件、220条记录，共440条。两个批次均通过R191审计，实际跨模型统计脚本退出0。模型使用BF16、官方聊天模板；没有训练、量化、权重编辑或激活干预。本报告不是独立最终测试，也不证明稳定的Skill适配机制。

相对Format的净收益很小，且所有双中心交互单元的任务Bootstrap区间包含零。当前最直接的限制是任务成功率地板、22题规模与尚未完成的独立适用性审核，不能将结果包装成特异能力发现。

## 绝对成功数

各列分母均为22；结构控制与对应Skill一一匹配，但并非严格token等长。

| 条件 | SmolLM2-1.7B | Qwen2.5-1.5B |
|---|---:|---:|
| None | 0 | 1 |
| Format | 0 | 2 |
| systematic-debugging | 0 | 2 |
| verification-before-completion | 0 | 2 |
| property-based-testing | 1 | 2 |
| mcp-builder | 1 | 3 |
| Debugging结构控制 | 0 | 1 |
| Verification结构控制 | 0 | 2 |
| Property结构控制 | 0 | 2 |
| MCP结构控制 | 0 | 1 |

Smol的两个Skill成功来自同一道mcp-structured-json-parity任务，不构成两项独立能力的证据。Qwen2.5存在大量受限评分环境的import拒绝；原始输出及冻结评分没有清洗或更改。拒绝原因不是Skill导致能力下降的因果解释。

## 逐题配对：Skill相对Format

区间单位为百分点。改善指Format失败而Skill成功，退步为相反转换。

| 模型 | Skill | 改善 | 退步 | 净收益pp | 95%任务Bootstrap区间pp |
|---|---|---:|---:|---:|---|
| Smol | Debugging | 0 | 0 | 0 | [0,0] |
| Smol | Verification | 0 | 0 | 0 | [0,0] |
| Smol | Property | 1 | 0 | +4.55 | [0,+13.64] |
| Smol | MCP | 1 | 0 | +4.55 | [0,+13.64] |
| Qwen2.5 | Debugging | 1 | 1 | 0 | [-13.64,+13.64] |
| Qwen2.5 | Verification | 0 | 0 | 0 | [0,0] |
| Qwen2.5 | Property | 2 | 2 | 0 | [-18.18,+18.18] |
| Qwen2.5 | MCP | 2 | 1 | +4.55 | [-9.09,+18.18] |

相同总分不代表相同题目表现。Qwen2.5的Debugging与Property均有双向转换。零宽区间只反映当前经验样本未观察到转换，不证明总体效果严格为零。

## 去除主效应与跨模型差异

同时计算Skill相对None、Format和自身结构控制的逐题收益。在模型与Skill两个轴去除加性主效应，所有交互单元的95%描述性区间均包含零。

以Format为基线，Skill顺序为Debugging、Verification、Property、MCP，Smol的双中心交互为[-0.568,-0.568,+1.705,-0.568]pp，Qwen2.5为相反数。Smol减Qwen2.5的原始收益差为[0,0,+4.545,0]pp，各区间也包含零。

两个模型、四个Skill的双中心矩阵秩必然不超过1。这是矩阵规模的数学限制，不能据此推断真实能力空间是一维。

统计使用10000次联合语义任务重采样，seed=206；各模型、条件共享抽样索引，保留逐题配对。存在多个探索比较，区间不作为确认性显著结论。22个语义任务不能按220个条件记录计算独立样本量；跨场景簇的更保守估计尚不能由本分析代替。

## 可复核产物

- 分析程序：sources/round206_cross_model_controls.py。
- 完整结果：outputs/round206_SmolLM2-1.7B-Instruct__Qwen2.5-1.5B-Instruct_cross_model_controls.json。
- Smol原始JSONL SHA256：a8baa8297c2af3b6ebea6cb4fcb2cbe2ede25ca244b9dcbe4b92a1fe55444d3e。
- Qwen2.5原始JSONL SHA256：9374e15ab8fae907a4a62924c087465d4ecaf6b0ab01bb02de22ff6ed3436c80。

## 当前边界与下一步

R205原会话82635仍运行，Qwen3-0.6B已经开始生成，之后为Qwen3.5与OLMo；每个模型全量审计后才纳入统计，不重启或修改冻结运行。

扩展数据当前为46/96开发场景、0/64校准、0/256最终；184个Skill–任务关系全部待独立审核。46任务的2300组输入预检不是2300次模型推理，也不是新增独立成功案例。结构控制尚未严格匹配token长度，不能据此分离纯长度效应。

继续完成五模型冻结队列，然后以完成审计的模型更新矩阵。数据扩展与独立审核先于校准和最终测试冻结；未建立可靠行为收益前，不恢复权重编辑或特异电路归因。R158撤回的长文档能力损害解释仍然撤回。R159历史恢复已完成，但Full是450-token摘录，不是完整Skill文档，也不是新任务独立复现。
