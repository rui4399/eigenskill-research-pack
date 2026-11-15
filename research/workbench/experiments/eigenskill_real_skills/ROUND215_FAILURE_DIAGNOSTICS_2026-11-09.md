# R215：已审计输出的失败诊断

只读取已冻结的评分结果，不提取修复代码、不放宽解析、不重新评分。异常名称只描述失败位置，不等于根因解释。预算耗尽与测试代码痕迹为可重叠辅助标记。

|模型|条件|结果分类及数量|预算耗尽|solution 自引用痕迹|
|---|---|---|---:|---:|
|SmolLM2-1.7B-Instruct|none|{'parse_or_container_rejection': 2, 'execution_AssertionError': 15, 'execution_AttributeError': 4, 'execution_NameError': 1}|0|2|
|SmolLM2-1.7B-Instruct|format-control|{'parse_or_container_rejection': 1, 'execution_AssertionError': 19, 'execution_KeyError': 1, 'execution_AttributeError': 1}|0|1|
|SmolLM2-1.7B-Instruct|systematic-debugging|{'parse_or_container_rejection': 21, 'execution_AssertionError': 1}|1|19|
|SmolLM2-1.7B-Instruct|verification-before-completion|{'static_rejection': 1, 'parse_or_container_rejection': 19, 'execution_AssertionError': 2}|0|18|
|SmolLM2-1.7B-Instruct|property-based-testing|{'parse_or_container_rejection': 12, 'execution_AssertionError': 9, 'success': 1}|2|7|
|SmolLM2-1.7B-Instruct|mcp-builder|{'execution_AssertionError': 12, 'parse_or_container_rejection': 9, 'success': 1}|0|7|
|SmolLM2-1.7B-Instruct|structure-control:systematic-debugging|{'parse_or_container_rejection': 19, 'execution_NameError': 1, 'execution_AssertionError': 2}|6|13|
|SmolLM2-1.7B-Instruct|structure-control:verification-before-completion|{'parse_or_container_rejection': 8, 'execution_NameError': 1, 'execution_AssertionError': 8, 'execution_AttributeError': 5}|1|8|
|SmolLM2-1.7B-Instruct|structure-control:property-based-testing|{'static_rejection': 1, 'parse_or_container_rejection': 6, 'execution_AssertionError': 12, 'execution_AttributeError': 3}|0|5|
|SmolLM2-1.7B-Instruct|structure-control:mcp-builder|{'parse_or_container_rejection': 16, 'execution_AssertionError': 4, 'execution_AttributeError': 1, 'execution_NameError': 1}|6|9|
|Qwen2.5-1.5B-Instruct|none|{'static_rejection': 3, 'execution_AssertionError': 12, 'execution_NameError': 2, 'parse_or_container_rejection': 2, 'execution_KeyError': 1, 'execution_AttributeError': 1, 'success': 1}|0|3|
|Qwen2.5-1.5B-Instruct|format-control|{'static_rejection': 6, 'execution_AssertionError': 10, 'execution_NameError': 1, 'execution_TypeError': 1, 'success': 2, 'execution_KeyError': 1, 'parse_or_container_rejection': 1}|0|1|
|Qwen2.5-1.5B-Instruct|systematic-debugging|{'static_rejection': 11, 'execution_AssertionError': 4, 'success': 2, 'execution_AttributeError': 3, 'parse_or_container_rejection': 1, 'execution_NameError': 1}|0|1|
|Qwen2.5-1.5B-Instruct|verification-before-completion|{'static_rejection': 8, 'execution_AssertionError': 3, 'success': 2, 'parse_or_container_rejection': 3, 'execution_AttributeError': 6}|0|2|
|Qwen2.5-1.5B-Instruct|property-based-testing|{'static_rejection': 5, 'execution_AssertionError': 10, 'success': 2, 'execution_NameError': 1, 'execution_TypeError': 1, 'execution_KeyError': 1, 'parse_or_container_rejection': 1, 'execution_AttributeError': 1}|0|2|
|Qwen2.5-1.5B-Instruct|mcp-builder|{'static_rejection': 8, 'execution_AssertionError': 6, 'execution_AttributeError': 2, 'execution_TypeError': 1, 'success': 3, 'execution_KeyError': 1, 'parse_or_container_rejection': 1}|0|1|
|Qwen2.5-1.5B-Instruct|structure-control:systematic-debugging|{'static_rejection': 3, 'execution_ValueError': 2, 'execution_NameError': 1, 'execution_AssertionError': 12, 'parse_or_container_rejection': 3, 'success': 1}|1|3|
|Qwen2.5-1.5B-Instruct|structure-control:verification-before-completion|{'static_rejection': 4, 'execution_ValueError': 1, 'execution_NameError': 1, 'execution_AssertionError': 9, 'execution_AttributeError': 1, 'parse_or_container_rejection': 4, 'success': 2}|0|2|
|Qwen2.5-1.5B-Instruct|structure-control:property-based-testing|{'static_rejection': 3, 'execution_ValueError': 1, 'execution_AssertionError': 10, 'execution_AttributeError': 1, 'parse_or_container_rejection': 5, 'success': 2}|0|1|
|Qwen2.5-1.5B-Instruct|structure-control:mcp-builder|{'static_rejection': 4, 'execution_ValueError': 2, 'execution_AssertionError': 12, 'execution_NameError': 1, 'parse_or_container_rejection': 2, 'success': 1}|0|1|
|Qwen3-0.6B|none|{'parse_or_container_rejection': 4, 'execution_NameError': 7, 'execution_AssertionError': 7, 'execution_AttributeError': 2, 'static_rejection': 1, 'success': 1}|0|14|
|Qwen3-0.6B|format-control|{'execution_NameError': 11, 'execution_AssertionError': 10, 'success': 1}|0|11|
|Qwen3-0.6B|systematic-debugging|{'parse_or_container_rejection': 16, 'execution_AssertionError': 3, 'execution_TypeError': 1, 'execution_AttributeError': 2}|0|14|
|Qwen3-0.6B|verification-before-completion|{'parse_or_container_rejection': 6, 'execution_AssertionError': 11, 'execution_AttributeError': 3, 'execution_TypeError': 1, 'success': 1}|0|6|
|Qwen3-0.6B|property-based-testing|{'parse_or_container_rejection': 8, 'execution_AssertionError': 6, 'execution_NameError': 4, 'static_rejection': 3, 'success': 1}|0|12|
|Qwen3-0.6B|mcp-builder|{'parse_or_container_rejection': 7, 'execution_AssertionError': 11, 'execution_AttributeError': 3, 'success': 1}|0|7|
|Qwen3-0.6B|structure-control:systematic-debugging|{'parse_or_container_rejection': 9, 'execution_NameError': 6, 'execution_AssertionError': 5, 'execution_AttributeError': 1, 'success': 1}|1|18|
|Qwen3-0.6B|structure-control:verification-before-completion|{'parse_or_container_rejection': 9, 'execution_NameError': 6, 'execution_AssertionError': 5, 'execution_AttributeError': 1, 'success': 1}|1|17|
|Qwen3-0.6B|structure-control:property-based-testing|{'parse_or_container_rejection': 9, 'execution_NameError': 7, 'execution_AssertionError': 5, 'success': 1}|0|19|
|Qwen3-0.6B|structure-control:mcp-builder|{'execution_NameError': 9, 'parse_or_container_rejection': 4, 'execution_AssertionError': 7, 'execution_AttributeError': 1, 'success': 1}|1|17|

solution. 字符串仅为输出中可能混入测试调用的提示，可能出现在注释等位置，不是已人工确认的错误。执行入口不表示代码具备功能正确性；AssertionError 可能发生在导入或测试阶段。本诊断不能把语法拒绝全部归因于格式，也不能据此声称 Skill 导致能力下降。

下一步在五模型完成后，对照逐题原始输出分析代表性失败；如需改变任务展示或输出协议，单独冻结新开发实验，不覆盖历史结果。
