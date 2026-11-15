# R246：新增开发任务的需求定向变异验收

实际调用冻结评分器12次，4个参考实现通过，8个额外定向错误实现被拒绝。没有模型生成、没有修改历史分数或任务文件。
这是作者编写的需求—负对照检查，不是独立审核，也不证明验收完整。

|任务|针对的需求|参考实现|额外错误实现|
|---|---|---|---|
|debug-saturating-counter|ordered_updates|通过|被拒绝|
|debug-saturating-counter|input_preservation|通过|被拒绝|
|verify-continuous-coverage|adjoining_intervals|通过|被拒绝|
|verify-continuous-coverage|input_preservation|通过|被拒绝|
|property-lower-bound-oracle|empty_bounds|通过|被拒绝|
|property-lower-bound-oracle|duplicate_boundary|通过|被拒绝|
|mcp-capability-intersection|fresh_result_sets|通过|被拒绝|
|mcp-capability-intersection|preserve_inputs|通过|被拒绝|

能力协商的 fresh_result_sets 负对照同时包含过度限制相交条件，因此其失败不能单独归因为共享集合；必须读取具体失败位置。该任务仍仅是本地集合契约，不是 MCP 协议一致性。
保留当前78题集成清单和原任务目录，逐文件SHA在运行前后相同。校准与最终测试未动；不将12次执行计作12个独立场景。
后续应对全部开发任务建立同类显式需求映射，并由实际独立审核者检查适用性和场景族；不能凭这些作者检查宣称已完成96个独立开发场景。
执行明细、错误栈、负对照源码和历史文件SHA见 outputs/round246_acceptance_mutations.json。
