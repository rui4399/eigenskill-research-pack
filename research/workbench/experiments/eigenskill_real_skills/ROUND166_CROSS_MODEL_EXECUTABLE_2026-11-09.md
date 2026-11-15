# R166 跨模型表达式修复与输出契约审计

日期：2026-11-09。新增OLMo-2-0425-1B-Instruct真实BF16 GPU运行48条，与R165 Qwen2.5-1.5B的48条逐题比较。8个相同开发场景，6条件；不是16个独立任务，不是新测试集复现。使用各自官方聊天模板、greedy、256-token预算；没有训练、量化或内部干预。

## 成功率分解

每格为严格JSON且行为通过 / 去围栏后行为通过（分母8）。去围栏为诊断，不改变主指标。

| 条件 | Qwen2.5-1.5B | OLMo2-1B |
|---|---:|---:|
| none | 2/8 / 4/8 | 0/8 / 1/8 |
| format | 0/8 / 1/8 | 0/8 / 2/8 |
| correct_document | 0/8 / 4/8 | 0/8 / 1/8 |
| alternative_verification-before-completion | 0/8 / 4/8 | 0/8 / 1/8 |
| alternative_property-based-testing | 0/8 / 2/8 | 0/8 / 0/8 |
| alternative_mcp-builder | 4/8 / 4/8 | 0/8 / 0/8 |

## 格式与预算分解

| 模型 | 条件 | JSON可解析 | 严格行为通过 | 预算耗尽 |
|---|---|---:|---:|---:|
| Qwen2.5-1.5B | none | 5/8 | 2/8 | 0/8 |
| Qwen2.5-1.5B | format | 0/8 | 0/8 | 0/8 |
| Qwen2.5-1.5B | correct_document | 0/8 | 0/8 | 0/8 |
| Qwen2.5-1.5B | alternative_verification-before-completion | 0/8 | 0/8 | 0/8 |
| Qwen2.5-1.5B | alternative_property-based-testing | 0/8 | 0/8 | 0/8 |
| Qwen2.5-1.5B | alternative_mcp-builder | 7/8 | 4/8 | 0/8 |
| OLMo2-1B | none | 0/8 | 0/8 | 0/8 |
| OLMo2-1B | format | 1/8 | 0/8 | 0/8 |
| OLMo2-1B | correct_document | 0/8 | 0/8 | 0/8 |
| OLMo2-1B | alternative_verification-before-completion | 0/8 | 0/8 | 0/8 |
| OLMo2-1B | alternative_property-based-testing | 0/8 | 0/8 | 1/8 |
| OLMo2-1B | alternative_mcp-builder | 0/8 | 0/8 | 3/8 |

## 配对变化

与各自None比较；修复和退化按同一道语义题配对统计，不能根据两个总正确数推断逐题转换。

| 模型 | 条件 | 严格：修复/退化 | 去围栏：修复/退化 |
|---|---|---:|---:|
| Qwen2.5-1.5B | format | 0/2 | 0/3 |
| Qwen2.5-1.5B | correct_document | 0/2 | 1/1 |
| Qwen2.5-1.5B | alternative_verification-before-completion | 0/2 | 0/0 |
| Qwen2.5-1.5B | alternative_property-based-testing | 0/2 | 0/2 |
| Qwen2.5-1.5B | alternative_mcp-builder | 2/0 | 1/1 |
| OLMo2-1B | format | 0/0 | 1/0 |
| OLMo2-1B | correct_document | 0/0 | 0/0 |
| OLMo2-1B | alternative_verification-before-completion | 0/0 | 0/0 |
| OLMo2-1B | alternative_property-based-testing | 0/0 | 0/1 |
| OLMo2-1B | alternative_mcp-builder | 0/0 | 0/1 |

## 协议与解释限制

- Qwen2.5-1.5B：48条唯一记录，提示token范围[95, 2358]；全部EOS=True；预算耗尽0条；任务哈希、完整文档、token重新计数、解码与评分回放通过。
- OLMo2-1B：48条唯一记录，提示token范围[82, 2527]；全部EOS=False；预算耗尽4条；任务哈希、完整文档、token重新计数、解码与评分回放通过。

去围栏诊断仅删除包裹整个输出的单一Markdown围栏；含附加解释、额外字段或无效JSON转义的输出仍失败。因此诊断成功率也不是模型潜在修复能力的完整测量，不应将剩余失败全部归为推理错误。
评分器和固定测试沿用R165，未根据OLMo结果调整。AST解释器允许等价算术表达式，禁止任意Python程序。所有测试只验证有限输入，不能证明程序完全正确。
完整systematic-debugging强调先调查根因再修复；本轮只提交局部表达式，未提供工具与完整调查轨迹，不能测量整个流程Skill的执行效用。
仅8个手写开发场景，且全为微型调试表达式；没有完成四领域96开发场景、适用性独立标注或结构长度联合控制。Alternative不等于Wrong；不能据此归因家族、架构或Skill专属机制。
本报告提供配对转换，不把小样本探索当成显著性发现。不选择表现最优文档宣称方法有效。当前仍处H1/H2测量开发，H3/H4方法与H5机制未获验证。

## 可复现文件

原始新增：outputs/round166_olmo_expression.jsonl及.meta.json；完整审计和逐题配对：outputs/round166_cross_model_audit.json；冻结任务：data/round165_expression_development.json。
运行（实验根目录）：`python3 sources/round163_run_open.py --model /home/rui/models/OLMo-2-0425-1B-Instruct --task-module round165_expression_tasks --cross-controls --out outputs/round166_olmo_expression.jsonl`。已有输出拒绝覆盖。
分析：`python3 sources/round166_compare_expression.py`。

## 后续研究门槛

先以明确代理权限和输入证据的任务扩充四领域开发集，运行前审查适用性与验收条件；评分器覆盖格式合规、语义行为和预算三部分。冻结开发协议后再扩充正式模型矩阵；最终测试与校准集继续隔离，不使用这些8题选择方法后声称独立复现。
