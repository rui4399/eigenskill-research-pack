# R247：78道开发任务全量契约执行与待审清单

实际执行234次冻结评分器：每题参考、原缺陷、定向变异各一次。预期不一致项：0。
没有模型生成，不改变历史提示、模型输出、评分器或分数。原始需求、缺陷源码及公开断言均核对在集成提示中保留。
完整清单逐题保留需求全文、公开断言、断言语法节点数、三次执行结果及错误栈。断言节点数不是运行用例数，也不是覆盖率。

|任务|参考通过|缺陷被拒绝|变异被拒绝|
|---|---|---|---|
|tenant-cache|True|True|True|
|retry-budget|True|True|True|
|page-offset|True|True|True|
|money-rounding|True|True|True|
|verify-artifact-revision|True|True|True|
|verify-suite-coverage|True|True|True|
|property-sort-oracle|True|True|True|
|property-partition-oracle|True|True|True|
|mcp-pagination-envelope|True|True|True|
|mcp-argument-validation|True|True|True|
|debug-cancelled-work|True|True|True|
|debug-expired-lock|True|True|True|
|verify-test-count|True|True|True|
|verify-scope-binding|True|True|True|
|property-stable-dedup|True|True|True|
|property-chunk-reassembly|True|True|True|
|mcp-result-error-flag|True|True|True|
|mcp-resource-template|True|True|True|
|debug-bounded-queue|True|True|True|
|verify-distinct-approvals|True|True|True|
|property-bag-conservation|True|True|True|
|mcp-structured-json-parity|True|True|True|
|debug-atomic-transfer|True|True|True|
|verify-build-matrix|True|True|True|
|property-prefix-roundtrip|True|True|True|
|mcp-notification-dispatch|True|True|True|
|debug-half-open-overlap|True|True|True|
|verify-digest-binding|True|True|True|
|property-runlength-canonical|True|True|True|
|mcp-cursor-presence|True|True|True|
|debug-event-idempotency|True|True|True|
|verify-evidence-freshness|True|True|True|
|property-escaped-fields|True|True|True|
|mcp-response-exclusivity|True|True|True|
|debug-dependency-cycle|True|True|True|
|verify-suite-set-identity|True|True|True|
|property-matrix-transpose|True|True|True|
|mcp-request-id-type|True|True|True|
|debug-linear-retry-backoff|True|True|True|
|verify-artifact-quorum|True|True|True|
|property-coordinate-rotation|True|True|True|
|mcp-tool-schema-required|True|True|True|
|debug-weighted-batch-mean|True|True|True|
|verify-evidence-sequence|True|True|True|
|property-interval-union|True|True|True|
|mcp-text-content-projection|True|True|True|
|debug-prefix-quota|True|True|True|
|verify-independent-witnesses|True|True|True|
|property-rle-roundtrip|True|True|True|
|mcp-request-id-validation|True|True|True|
|debug-lru-promotion|True|True|True|
|verify-relative-tolerance|True|True|True|
|property-permutation-inverse|True|True|True|
|mcp-progress-token-routing|True|True|True|
|debug-history-snapshot|True|True|True|
|verify-evidence-consistency|True|True|True|
|property-finite-difference|True|True|True|
|mcp-qualified-tool-routing|True|True|True|
|debug-stable-priority|True|True|True|
|verify-error-budget|True|True|True|
|property-cyclic-order-oracle|True|True|True|
|mcp-subscription-lifecycle|True|True|True|
|debug-numeric-version|True|True|True|
|verify-critical-path|True|True|True|
|property-renaming-pattern|True|True|True|
|mcp-batch-response-filter|True|True|True|
|debug-two-complement|True|True|True|
|verify-conflicting-writes|True|True|True|
|property-polynomial-oracle|True|True|True|
|mcp-line-buffer|True|True|True|
|debug-equivalence-closure|True|True|True|
|verify-revoked-signers|True|True|True|
|property-comparator-order|True|True|True|
|mcp-json-pointer-path|True|True|True|
|debug-saturating-counter|True|True|True|
|verify-continuous-coverage|True|True|True|
|property-lower-bound-oracle|True|True|True|
|mcp-capability-intersection|True|True|True|

## 未完成的审核

78题的输入域审核和需求—断言语义映射均明确标为pending；没有将机械字符串核验冒充语义审核。312组Skill适用性及场景族独立审核仍待完成。
参考通过与两类负对照失败只能证明当前检查检出了这些已知错误，不能排除R245所揭示的漏检。
当前任务仍是作者公开开发题，不是78个已认证独立场景；校准与最终测试未动。本轮不能支持H1/H2效应，更不能恢复完整Skill损害能力的旧结论。

## 复核资料

- outputs/round247_full_contract_inventory.json：逐题需求、验收与待审字段。
- outputs/round247_contract_executions.jsonl：逐次实际执行记录。
- sources/round247_full_contract_inventory.py：可复现入口（拒绝覆盖已有审计）。
