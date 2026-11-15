# R241：提交边界配对诊断 SmolLM2-1.7B-Instruct

80条输出完整核验通过；4道公开开发任务，40组重复条件配对。所有失败保留，无重新评分。

| 条件 | 当前成功/4 | 边界版成功/4 | 修复题数 | 退步题数 |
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

|当前阶段 → 边界版阶段|记录数|
|---|---:|
|execution_AssertionError -> execution_AssertionError|7|
|execution_AssertionError -> execution_NameError|2|
|execution_AssertionError -> execution_TypeError|1|
|execution_AssertionError -> parse_or_container_rejection|7|
|execution_AssertionError -> static_rejection|1|
|execution_NameError -> parse_or_container_rejection|2|
|execution_NameError -> static_rejection|3|
|parse_or_container_rejection -> execution_AssertionError|1|
|parse_or_container_rejection -> parse_or_container_rejection|15|
|parse_or_container_rejection -> static_rejection|1|

以上仅描述评分流程位置，不能把进入执行等同于能力恢复。输出预算命中数：{"boundary": 3, "current": 3}；此标记与失败类别可重叠。

四道原题不能支持总体稳定收益或因果机制结论。40组配对不是40道独立任务。不得将公开开发诊断称为独立复现。

原始输出 SHA256：98ee4c01345326ac082545a6e88e64ae6e4b3ec762f8ddb82a712f19023592d9；逐题转换见 round241_SmolLM2-1.7B-Instruct_paired_protocol_analysis.json。
