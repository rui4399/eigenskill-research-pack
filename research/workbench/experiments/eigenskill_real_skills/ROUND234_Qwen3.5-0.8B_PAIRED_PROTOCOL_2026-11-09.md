# R234：配对指令诊断 Qwen3.5-0.8B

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
|execution_AssertionError -> execution_AssertionError|15|
|execution_AssertionError -> execution_NameError|1|
|execution_NameError -> execution_AssertionError|6|
|execution_NameError -> execution_NameError|10|
|execution_TypeError -> execution_AssertionError|2|
|execution_TypeError -> execution_NameError|1|
|parse_or_container_rejection -> execution_AssertionError|2|
|parse_or_container_rejection -> parse_or_container_rejection|1|
|parse_or_container_rejection -> static_rejection|1|
|static_rejection -> execution_AssertionError|1|

以上仅描述评分流程位置，不能把进入执行等同于能力恢复。输出预算命中数：{"original": 1}；此标记与失败类别可重叠。

四道原题不能支持总体稳定收益或因果机制结论。40组配对不是40道独立任务。不得将公开开发诊断称为独立复现。

原始输出 SHA256：8455a49d6e4ab1b360a966b07fb877f65178c0e087277893f87c9198a8d1362a；逐题转换见 round234_Qwen3.5-0.8B_paired_protocol_analysis.json。
