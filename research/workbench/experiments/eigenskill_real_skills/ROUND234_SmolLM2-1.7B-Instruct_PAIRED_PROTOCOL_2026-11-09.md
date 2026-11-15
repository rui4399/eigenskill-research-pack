# R234：配对指令诊断 SmolLM2-1.7B-Instruct

80条输出完整核验通过；4道公开开发任务，40组重复条件配对。所有失败保留，无重新评分。

| 条件 | 原始成功/4 | 修复成功/4 | 修复题数 | 退步题数 |
|---|---:|---:|---:|---:|
| format-control | 0 | 0 | 0 | 0 |
| mcp-builder | 0 | 0 | 0 | 0 |
| none | 0 | 0 | 0 | 0 |
| property-based-testing | 0 | 0 | 0 | 0 |
| structure-control:mcp-builder | 0 | 0 | 0 | 0 |
| structure-control:property-based-testing | 0 | 0 | 0 | 0 |
| structure-control:systematic-debugging | 0 | 0 | 0 | 0 |
| structure-control:verification-before-completion | 0 | 0 | 0 | 0 |
| systematic-debugging | 0 | 0 | 0 | 0 |
| verification-before-completion | 0 | 0 | 0 | 0 |

## 评分阶段转换

|原始阶段 → 修复阶段|记录数|
|---|---:|
|execution_AssertionError -> execution_AssertionError|14|
|execution_NameError -> execution_NameError|1|
|execution_NameError -> parse_or_container_rejection|1|
|parse_or_container_rejection -> execution_AssertionError|4|
|parse_or_container_rejection -> execution_NameError|3|
|parse_or_container_rejection -> parse_or_container_rejection|15|
|static_rejection -> execution_NameError|1|
|static_rejection -> parse_or_container_rejection|1|

以上仅描述评分流程位置，不能把进入执行等同于能力恢复。输出预算命中数：{"revised": 3, "original": 4}；此标记与失败类别可重叠。

四道原题不能支持总体稳定收益或因果机制结论。40组配对不是40道独立任务。不得将公开开发诊断称为独立复现。

原始输出 SHA256：e79d90005f15e42b3dddaaf8ef2fd036bfa113734f427e88f7907d5bca719395；逐题转换见 round234_SmolLM2-1.7B-Instruct_paired_protocol_analysis.json。
