# R227：场景族审核准备与样本量边界

本轮只读取任务、关系待审包与候选场景族，不读取模型输出。不新增模型生成，不改冻结输入，也不替代独立审核。

66个作者任务当前保守归为50个候选场景族。四个作者领域任务数为：{'debugging': 18, 'verification': 16, 'property': 16, 'mcp': 16}。作者领域不等于Skill适用性。

## 多任务候选场景族

|候选场景族|任务|
|---|---|
|cache-state-boundary-candidate|tenant-cache、debug-lru-promotion|
|consecutive-run-representation|property-runlength-canonical、property-rle-roundtrip|
|contiguous-event-evidence-terminal-marker|verify-evidence-sequence、verify-evidence-consistency|
|directed-dependency-cycle-detection|debug-dependency-cycle、verify-critical-path|
|evidence-distinct-actor-quorum|verify-distinct-approvals、verify-artifact-quorum、verify-independent-witnesses|
|jsonrpc-request-id-boundary|mcp-request-id-type、mcp-request-id-validation、mcp-progress-token-routing|
|jsonrpc-request-notification-response|mcp-notification-dispatch、mcp-batch-response-filter|
|length-prefixed-codec-roundtrip|property-prefix-roundtrip、property-finite-difference|
|permutation-inverse-composition|property-permutation-inverse、property-cyclic-order-oracle、property-renaming-pattern|
|required-suite-evidence|verify-suite-coverage、verify-suite-set-identity|
|sort-property-strength|property-sort-oracle、debug-stable-priority、debug-numeric-version|
|weighted-batch-mean-empty-partitions|debug-weighted-batch-mean、verify-error-budget|

## 跨族复核优先队列

以下为需求文本词集合Jaccard最高的15组，仅用于安排人工复核顺序。相似不代表必须合并；不相似也不证明独立。尚未据此修改任何场景族。

|任务A|任务B|词集合重合率|
|---|---|---:|
|mcp-request-id-type|mcp-response-exclusivity|0.333|
|debug-half-open-overlap|property-interval-union|0.324|
|mcp-notification-dispatch|mcp-response-exclusivity|0.245|
|verify-build-matrix|verify-suite-set-identity|0.245|
|verify-build-matrix|verify-digest-binding|0.244|
|page-offset|tenant-cache|0.241|
|verify-scope-binding|verify-suite-set-identity|0.240|
|mcp-request-id-type|mcp-tool-schema-required|0.234|
|page-offset|retry-budget|0.212|
|money-rounding|page-offset|0.206|
|mcp-notification-dispatch|mcp-request-id-validation|0.200|
|property-bag-conservation|property-stable-dedup|0.200|
|retry-budget|tenant-cache|0.200|
|debug-atomic-transfer|debug-bounded-queue|0.195|
|verify-digest-binding|verify-evidence-freshness|0.195|

## 审核与推进规则

审核者逐族检查核心决策、失败模式、测试预言机和解法是否高度共享，提出保留、合并或拆分，并记录理由及身份。跨族队列之外仍需覆盖全部任务，不能只审最高相似项。所有相关变体绑定同一数据划分。

当前独立场景数量尚未确认，不能用66任务或50候选族宣称达到96个独立开发场景。264组适用关系全待审；校准0/64，最终0/256。当前资料没有独立审核者结论，不填造审核身份或标签。

下一批任务优先补充新的决策机制与失败类型，先与此包做语义重叠审核，再纳入开发清单。现有低成功率仍需先检查任务与输出协议适配，再考虑预测器或机制实验。
