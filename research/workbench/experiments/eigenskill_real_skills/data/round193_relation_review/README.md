# Skill–任务关系独立审核包

本包包含26个作者构造开发场景与4份真实Skill的104组组合。当前全部待审，独立审核完成数为0。不包含模型预测、成功率、作者领域相关性标签或模型排名，避免按结果回填关系；任务名称仍可能透露领域，因此不宣称完全盲审。完整Skill文本和SHA256见review_packet.json。

请审核者先读完整Skill与任务要求，填写review_form.csv中的relation、confidence、quoted_rule、rationale、reviewer_id及reviewed_at。不得根据后续模型输出改标签。接受的relation为Relevant、Irrelevant、Conflicting、Unresolved；不能仅凭名称或同域/跨域决定。

- Relevant：指出至少一条可操作规则，解释其如何帮助完成当前任务的具体决策；区分直接功能帮助与通用工作建议。
- Irrelevant：阅读后未发现适用的实质规则，且未发现明确冲突；跨域本身不是充分证据。
- Conflicting：引用具体规则，并指出它与哪条显式任务要求不能同时满足；篇幅长、模型失败或看似无用不是冲突证据。
- Unresolved：材料不足、适用性依赖额外假设或审核者无法确定；记录缺失信息，不强迫三分类。

confidence建议填写low/medium/high。rationale应说明功能组件与完整Skill工作流程之间的覆盖差距。修改任何任务或Skill后，应生成新版本而非复用旧标签。

正式冻结关系前建议由两名未查看模型结果的审核者独立填写，再对分歧做有记录的裁决。本包本身不是独立审核结果，也没有实现该审核流程；不能据此发布Relevant/Irrelevant/Conflicting分组效应。已观察过模型结果的作者填写只能记为作者提案。
