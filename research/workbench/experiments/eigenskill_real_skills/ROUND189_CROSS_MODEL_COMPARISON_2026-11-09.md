# R189：冻结开发矩阵的双模型配对比较

两模型各90条真实BF16生成，18道相同公开开发任务，None与四完整Skill。官方模板各自不同，user逐字一致；R184/R185原输入、解码与执行重放审计均已通过。原严格成绩不改。

| 模型 | 条件 | 严格成功/18 | py别名诊断成功/18 | 进入执行 | 格式/静态拒绝 | 执行失败 | 耗尽生成预算 |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-1.5B-Instruct | mcp-builder | 1 | 1 | 9 | 9 | 8 | 0 |
| Qwen2.5-1.5B-Instruct | none | 0 | 1 | 13 | 5 | 13 | 0 |
| Qwen2.5-1.5B-Instruct | property-based-testing | 1 | 1 | 13 | 5 | 12 | 0 |
| Qwen2.5-1.5B-Instruct | systematic-debugging | 1 | 1 | 7 | 11 | 6 | 0 |
| Qwen2.5-1.5B-Instruct | verification-before-completion | 1 | 1 | 8 | 10 | 7 | 0 |
| OLMo-2-0425-1B-Instruct | mcp-builder | 0 | 0 | 0 | 18 | 0 | 0 |
| OLMo-2-0425-1B-Instruct | none | 0 | 0 | 1 | 17 | 1 | 0 |
| OLMo-2-0425-1B-Instruct | property-based-testing | 0 | 0 | 0 | 18 | 0 | 0 |
| OLMo-2-0425-1B-Instruct | systematic-debugging | 0 | 0 | 0 | 18 | 0 | 3 |
| OLMo-2-0425-1B-Instruct | verification-before-completion | 0 | 0 | 0 | 18 | 0 | 0 |

py别名敏感性诊断对两模型统一应用，只重评完整单一py围栏，不清理外围解释或放宽AST权限。诊断不是新的模型生成，也不替代严格历史分数。

逐题相对None的修复/退步、5000次任务配对bootstrap区间、跨模型增益差、每条别名重评和原始文件SHA256见 outputs/round189_cross_model_comparison.json。区间单位是18道任务，不是180条条件记录；无观测变异时区间可退化，不能解读为证明总体效应精确为零。

当前低成功率与格式拒绝限制了效应判断。不能据此确认Skill特异性、模型家族机制或预测选择方法收益。结构控制只有R188输入预检，尚无行为结果。本比较仅使用冻结的18个开发场景；场景扩充进度另见R190报告。
