# R164 跨 Skill 开放任务开发矩阵

日期：2026-11-09。SmolLM2-1.7B-Instruct，BF16、greedy，未量化，未训练，无权重和激活修改。8道R163开发原题，每题运行None、Format和四份完整真实Skill文档，共48条。不是新的独立测试集。

| 条件/文档 | 严格JSON契约成功 | 去围栏诊断成功 |
|---|---:|---:|
| none | 0/8 | 0/8 |
| format | 1/8 | 1/8 |
| systematic-debugging | 0/8 | 0/8 |
| verification-before-completion | 1/8 | 1/8 |
| property-based-testing | 0/8 | 0/8 |
| mcp-builder | 0/8 | 0/8 |

## Skill文档 × 任务领域（严格成功，每格2题）

| 文档 | Debugging | Verification | Property | MCP |
|---|---:|---:|---:|---:|
| systematic-debugging | 0/2 | 0/2 | 0/2 | 0/2 |
| verification-before-completion | 1/2 | 0/2 | 0/2 | 0/2 |
| property-based-testing | 0/2 | 0/2 | 0/2 | 0/2 |
| mcp-builder | 0/2 | 0/2 | 0/2 | 0/2 |

## 审计与解释边界

48条唯一任务条件记录、完整任务后缀和SHA256、上下文预算、重新评分与原始成功字段一致性均通过。提示token范围[94, 2500]。生成预算耗尽2条；全部EOS结束：False。
依赖校验在GPU加载前完成；本次记录随机种子163及runner/grader哈希。没有依照结果改变任务、Skill或严格评分。去围栏仍只作诊断。
每个领域仅2题，不能检验稳定交互。其他Skill只是Alternative条件，未独立标注Irrelevant或Conflicting，不能把非目标Skill直接视为错误策略。Format与真实文档没有长度匹配，尚不能分离长度/结构/语义机制。
Verification旧测试题可能内容判断正确却违反字段枚举；严格契约失败不等于推理全错。当前完成题中的提供证据与亲自执行验证存在情景适用性问题，需在后续任务中明确代理权限与证据来源，保留本轮结果不事后改题。

## 下一步

完善能执行的代码修复和接口契约任务，独立审查场景和适用性标签，再扩大到96个开发场景与5模型；最终256场景继续封存规划，不使用开发题冒充最终测试。H1/H2仍未达到稳定效用证据门槛，H3/H4暂不进入方法效果宣称。

## 复现

运行：python3 sources/round163_run_open.py --model /home/rui/models/SmolLM2-1.7B-Instruct --cross-controls --out outputs/round164_smol_cross_open.jsonl（路径以实验目录为工作目录；已存在输出会拒绝覆盖）。
分析：python3 sources/round164_analyze.py。原始记录outputs/round164_smol_cross_open.jsonl，元数据同名.meta.json，审计outputs/round164_audit.json。
