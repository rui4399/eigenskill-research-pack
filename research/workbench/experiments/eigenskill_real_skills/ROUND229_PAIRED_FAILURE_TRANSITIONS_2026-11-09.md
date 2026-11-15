# R229：Skill 条件下的逐题失败阶段转换

本轮补充 R192 的边际计数与 R228 的错误分类：比较同一道题的两条冻结输出，不重新评分，也不重新生成。每个比较包含22道公开开发任务，不等于22个已确认独立场景。

|模型|Skill|对照|净成功数变化|拒绝→成功|执行失败→成功|成功→拒绝|成功→执行失败|拒绝→执行失败|执行失败→拒绝|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
|SmolLM2-1.7B-Instruct|systematic-debugging|none|0|0|0|0|0|0|19|
|SmolLM2-1.7B-Instruct|systematic-debugging|format-control|0|0|0|0|0|0|20|
|SmolLM2-1.7B-Instruct|systematic-debugging|structure-control:systematic-debugging|0|0|0|0|0|1|3|
|SmolLM2-1.7B-Instruct|verification-before-completion|none|0|0|0|0|0|0|18|
|SmolLM2-1.7B-Instruct|verification-before-completion|format-control|0|0|0|0|0|0|19|
|SmolLM2-1.7B-Instruct|verification-before-completion|structure-control:verification-before-completion|0|0|0|0|0|0|12|
|SmolLM2-1.7B-Instruct|property-based-testing|none|1|0|1|0|0|0|10|
|SmolLM2-1.7B-Instruct|property-based-testing|format-control|1|0|1|0|0|0|11|
|SmolLM2-1.7B-Instruct|property-based-testing|structure-control:property-based-testing|1|1|0|0|0|0|6|
|SmolLM2-1.7B-Instruct|mcp-builder|none|1|0|1|0|0|1|8|
|SmolLM2-1.7B-Instruct|mcp-builder|format-control|1|0|1|0|0|1|9|
|SmolLM2-1.7B-Instruct|mcp-builder|structure-control:mcp-builder|1|1|0|0|0|8|2|
|Qwen2.5-1.5B-Instruct|systematic-debugging|none|1|0|1|0|0|1|8|
|Qwen2.5-1.5B-Instruct|systematic-debugging|format-control|0|0|1|1|0|1|5|
|Qwen2.5-1.5B-Instruct|systematic-debugging|structure-control:systematic-debugging|1|0|1|0|0|1|7|
|Qwen2.5-1.5B-Instruct|verification-before-completion|none|1|0|1|0|0|1|7|
|Qwen2.5-1.5B-Instruct|verification-before-completion|format-control|0|0|0|0|0|1|5|
|Qwen2.5-1.5B-Instruct|verification-before-completion|structure-control:verification-before-completion|0|0|1|0|1|2|5|
|Qwen2.5-1.5B-Instruct|property-based-testing|none|1|0|2|0|1|2|3|
|Qwen2.5-1.5B-Instruct|property-based-testing|format-control|0|0|2|0|2|4|3|
|Qwen2.5-1.5B-Instruct|property-based-testing|structure-control:property-based-testing|0|0|2|0|2|5|3|
|Qwen2.5-1.5B-Instruct|mcp-builder|none|2|0|2|0|0|1|5|
|Qwen2.5-1.5B-Instruct|mcp-builder|format-control|1|0|2|0|1|2|4|
|Qwen2.5-1.5B-Instruct|mcp-builder|structure-control:mcp-builder|2|0|2|0|0|1|4|
|Qwen3-0.6B|systematic-debugging|none|-1|0|0|1|0|0|10|
|Qwen3-0.6B|systematic-debugging|format-control|-1|0|0|1|0|0|15|
|Qwen3-0.6B|systematic-debugging|structure-control:systematic-debugging|-1|0|0|1|0|1|7|
|Qwen3-0.6B|verification-before-completion|none|0|0|0|0|0|1|2|
|Qwen3-0.6B|verification-before-completion|format-control|0|0|0|0|0|0|6|
|Qwen3-0.6B|verification-before-completion|structure-control:verification-before-completion|0|0|0|0|0|4|1|
|Qwen3-0.6B|property-based-testing|none|0|0|1|0|1|0|6|
|Qwen3-0.6B|property-based-testing|format-control|0|0|1|0|1|0|11|
|Qwen3-0.6B|property-based-testing|structure-control:property-based-testing|0|0|1|0|1|3|5|
|Qwen3-0.6B|mcp-builder|none|0|0|0|0|0|1|3|
|Qwen3-0.6B|mcp-builder|format-control|0|0|0|0|0|0|7|
|Qwen3-0.6B|mcp-builder|structure-control:mcp-builder|0|0|0|0|0|1|4|
|Qwen3.5-0.8B|systematic-debugging|none|0|0|0|0|0|1|7|
|Qwen3.5-0.8B|systematic-debugging|format-control|-2|0|0|0|2|0|4|
|Qwen3.5-0.8B|systematic-debugging|structure-control:systematic-debugging|0|0|0|0|0|0|6|
|Qwen3.5-0.8B|verification-before-completion|none|1|0|1|0|0|1|3|
|Qwen3.5-0.8B|verification-before-completion|format-control|-1|0|1|0|2|1|1|
|Qwen3.5-0.8B|verification-before-completion|structure-control:verification-before-completion|1|0|1|0|0|2|2|
|Qwen3.5-0.8B|property-based-testing|none|-1|0|0|0|1|0|5|
|Qwen3.5-0.8B|property-based-testing|format-control|-3|0|0|0|3|1|4|
|Qwen3.5-0.8B|property-based-testing|structure-control:property-based-testing|-1|0|0|0|1|1|6|
|Qwen3.5-0.8B|mcp-builder|none|0|0|0|0|0|0|5|
|Qwen3.5-0.8B|mcp-builder|format-control|-2|0|0|0|2|1|4|
|Qwen3.5-0.8B|mcp-builder|structure-control:mcp-builder|0|0|0|0|0|0|6|

## 解释边界

拒绝→执行失败只表示进入评分执行阶段，不是修复成功。拒绝→成功与执行失败→成功都是严格协议下观测到的逐题成功转换，但不能单凭此表分解语义规则和格式的因果贡献。两条输出来自不同提示，内部实现、长度与生成轨迹都可能变化。

不报告“仅在已执行样本上的成功率”作为条件效果：能否进入执行本身受提示条件影响，按它筛选会改变比较样本。所有净变化均使用同一组22道任务。预算标记在逐题数据中保留。

本轮48项比较属于历史公开开发结果的描述性诊断，不新增显著性声明，不根据这些结果给任务补写适用性标签。跨领域 Skill 仍称 Alternative，不能自动称 Wrong。后续应先完成场景族与适用性审核，再用新冻结任务检验候选收益。
