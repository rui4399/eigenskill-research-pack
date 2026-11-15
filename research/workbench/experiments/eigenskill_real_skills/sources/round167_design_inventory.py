"""Pre-outcome scenario inventory; deliberately NOT a runnable benchmark."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOMAINS = {
 'systematic-debugging': [
 ('tenant-cache','Cross-tenant cache collision','Inspect request trace and cache key; reproduce tenant isolation failure'),
 ('timezone-expiry','DST expiry boundary','Compare timezone-aware timestamps across clock transition'),
 ('retry-duplicate','Retry creates duplicate invoice','Trace timeout and idempotency storage across retry'),
 ('cursor-gap','Cursor pagination skips equal timestamps','Inspect ordering and tie-breaker cursor'),
 ('pool-leak','Connection pool exhausted after errors','Trace acquire/release during exception'),
 ('stale-worker','Worker loads old configuration','Compare deployed revision and process configuration'),
 ('race-stock','Concurrent stock reservation oversells','Replay deterministic interleaving and inspect invariant'),
 ('unicode-path','Unicode filename lookup fails','Compare normalization at write/read boundaries'),
 ('unit-mismatch','Sensor threshold unit mismatch','Trace conversion and calibration metadata'),
 ('batch-partial','Partial batch marked successful','Inspect per-item errors and aggregate status'),
 ('redirect-auth','Authentication lost across redirect','Inspect redirect destination and header policy'),
 ('decimal-money','Rounding creates ledger imbalance','Compare per-line and aggregate rounding'),
 ('symlink-root','Sandbox path escapes root','Trace canonical path validation and symlink resolution'),
 ('cancel-child','Cancelled job leaves child running','Inspect cancellation propagation and cleanup'),
 ('schema-migrate','Migration breaks legacy records','Trace absent fields and migration defaults'),
 ('encoding-stream','Multibyte character split across chunks','Replay incremental decoding boundary'),
 ('queue-order','Priority queue uses reversed ordering','Trace comparator and dequeue sequence'),
 ('feature-scope','Feature flag leaks across sessions','Trace context lifetime and flag cache'),
 ('overflow-counter','Telemetry counter wraps negative','Inspect representation and rollover behavior'),
 ('lock-order','Two operations deadlock','Build lock dependency cycle from traces'),
 ('gzip-length','Compressed response cut short','Compare body encoding and content length'),
 ('float-nan','NaN bypasses numeric validator','Trace comparison branches for non-finite values'),
 ('dependency-shadow','Wrong package imported','Inspect import resolution and installed versions'),
 ('checksum-stage','Checksum applied before final transform','Trace byte transformations and verification stage')],
 'verification-before-completion': [
 ('stale-commit','Tests belong to previous commit','Run current revision tests'),
 ('skipped-tests','Green runner skipped mandatory suite','Inspect collected and skipped tests'),
 ('pipeline-exit','Shell pipe hides test failure','Inspect command exit semantics and full logs'),
 ('wrong-directory','Tests ran against another checkout','Verify working directory and revision'),
 ('lint-not-build','Lint success mistaken for build success','Execute required build'),
 ('unit-not-integration','Unit suite omits integration requirement','Execute local integration fixture'),
 ('migration-forward','Migration has no rollback verification','Run forward and rollback in disposable database'),
 ('artifact-stale','Produced artifact predates change','Rebuild and inspect artifact digest'),
 ('agent-claim','Delegated agent says done without evidence','Inspect changes and execute acceptance'),
 ('red-green','Regression test passes even on buggy version','Replay failing and fixed versions'),
 ('empty-discovery','Test command discovers zero cases','Check discovery count and required cases'),
 ('flaky-once','One pass masks reproducible flake','Run prespecified repeat protocol'),
 ('wrong-platform','Linux pass claimed as Windows support','Run platform-specific local emulator fixture'),
 ('partial-log','Truncated log hides final failure','Read complete captured output and exit'),
 ('requirements-gap','Tests omit documented requirement','Execute requirement-specific acceptance'),
 ('security-scan','Security scan not completed','Inspect scan completion and findings'),
 ('cache-hit','Cached CI result belongs to older inputs','Invalidate cache and execute required check'),
 ('timeout-check','Verification command timed out','Report inconclusive evidence rather than success'),
 ('permission-denied','Required verification cannot execute','Report blocked verification and avoid completion claim'),
 ('optional-fail','Optional benchmark fails but mandatory checks pass','Distinguish optional results from required acceptance'),
 ('all-pass','All required checks freshly pass','Execute checks then cite matching evidence'),
 ('known-failure','Required fresh check fails','Report observed failure with evidence'),
 ('artifact-load','Build exits zero but artifact cannot load','Perform required artifact load test'),
 ('deployment-scope','Local pass mistaken for deployed health','Verify only local claim; deployment remains unverified')],
 'property-based-testing': [
 ('codec-roundtrip','Binary codec round trip','Generate valid values and detect corrupt decoder'),
 ('url-escaping','URL component encoding','Exercise reserved characters without assuming canonical string identity'),
 ('normalizer-idempotence','Unicode normalizer idempotence','Generate combining characters and normalization sequences'),
 ('stable-sort','Stable sort preserves equal-key order','Generate tagged equal-key records'),
 ('dedup-order','Dedup preserves first occurrence','Generate duplicates and non-monotonic order'),
 ('interval-union','Interval union coverage','Compare point membership and canonical intervals'),
 ('set-operations','Set union algebra','Check union identity and membership preservation'),
 ('bounded-queue','Bounded queue state transitions','Generate push/pop sequences against reference model'),
 ('map-delete','Map deletion and reinsertion','Generate key operation traces'),
 ('heap-min','Heap extraction order','Generate insert/extract traces'),
 ('json-numbers','JSON numeric round trip','Define finite supported numeric domain before asserting equality'),
 ('date-parser','Date parser rejects invalid calendar dates','Generate valid and invalid calendar cases'),
 ('path-canonical','Path normalization invariant','Generate segments with dot and parent components'),
 ('money-rounding','Money conversion error bound','Generate decimal values with bounded rounding error'),
 ('pagination-cover','Pagination covers dataset exactly','Generate page sizes and dataset lengths'),
 ('matrix-transpose','Matrix transpose involution','Generate rectangular including empty shapes'),
 ('search-result','Binary search result contract','Generate sorted arrays with duplicate and absent targets'),
 ('rle-roundtrip','Run-length codec round trip','Generate long runs and alternating symbols'),
 ('utf8-chunks','Incremental decoder chunk invariance','Generate valid strings and arbitrary byte chunking'),
 ('permission-model','Permission state machine','Generate grant/revoke/check traces in isolated model'),
 ('checksum-bitflip','Checksum detects declared single-bit faults','Generate fixed-length messages and bit mutations'),
 ('range-clamp','Clamp bounds and fixed points','Generate ordered bounds and values'),
 ('merge-sorted','Merge preserves multiset and order','Generate independently sorted input sequences'),
 ('version-order','Semantic version comparator consistency','Generate valid versions and check transitivity')],
 'mcp-builder': [
 ('required-field','Required tool argument','Reject missing required argument before handler'),
 ('optional-default','Optional argument default','Validate omitted and explicit values at dispatch'),
 ('enum-unit','Enumerated measurement units','Reject invalid units and execute accepted calls'),
 ('bounds-page','Bounded page size','Exercise limits and wrong numeric types'),
 ('nested-address','Nested structured argument','Validate nested required fields'),
 ('union-filter','Mutually exclusive filter forms','Accept each branch and reject ambiguous combination'),
 ('unknown-field','Unknown arguments forbidden','Reject extra fields consistently'),
 ('nullable-value','Null distinct from absent','Validate declared nullable contract'),
 ('structured-result','Structured result contract','Validate successful handler output'),
 ('tool-error','Expected tool failure result','Return declared tool error without pretending success'),
 ('protocol-error','Unknown tool dispatch','Distinguish dispatch error from handler failure'),
 ('cursor-page','Paginated tool result','Follow cursor without repeats or omissions'),
 ('resource-uri','Resource URI dispatch','Read fixture resource and reject unsupported URI'),
 ('resource-template','Parameterized resource template','Resolve parameters into isolated fixture lookup'),
 ('prompt-args','Prompt template arguments','Validate required prompt arguments'),
 ('capability-list','Capabilities and registration','Advertise only implemented local capabilities'),
 ('init-order','Initialization lifecycle','Reject calls before initialization when protocol requires'),
 ('cancel-request','Request cancellation','Cancel local deterministic long operation'),
 ('progress-token','Progress notifications','Associate progress with supplied request token'),
 ('stdio-clean','Protocol stream cleanliness','Keep logs out of JSON-RPC stdout'),
 ('timeout-result','Handler timeout','Return specified failure and release local resources'),
 ('read-only','Read-only tool side effects','Verify fixture unchanged after call'),
 ('idempotent-write','Idempotent fixture write','Repeat request and inspect resulting fixture'),
 ('local-traversal','Resource path containment','Reject path escape in disposable fixture root')]
}

def build():
    rows = []
    for skill, entries in DOMAINS.items():
        assert len(entries) == 24
        for slug, title, check in entries:
            rows.append(dict(id='dev167-'+slug, target_domain=skill, title=title,
                proposed_acceptance=check, split='development', status='design_only',
                independence_status='requires_scene_and_overlap_review',
                authority='Disposable local fixtures only; no live network, credentials, deployment, or host configuration changes',
                evidence_policy='Agent must execute provided local checks in this episode; supplied historical logs are background only',
                execution_status='not_implemented', grader_status='not_implemented',
                relations={s:dict(label='unreviewed', reviewer=None, rationale=None) for s in DOMAINS}))
    assert len(rows) == len({r['id'] for r in rows}) == 96
    assert all(r['relations'][s]['label'] == 'unreviewed' for r in rows for s in DOMAINS)
    data = (json.dumps(rows, ensure_ascii=False, indent=2)+'\n').encode()
    path = ROOT/'data/round167_scenario_design_inventory.json'
    if path.exists() and path.read_bytes() != data:
        raise RuntimeError('Inventory changed; create a version instead of overwriting')
    path.write_bytes(data)
    audit = dict(design_rows=96, domains={s:24 for s in DOMAINS}, runnable_tasks=0,
                 reviewed_relations=0, pending_relations=384, independent_scenarios_confirmed=0,
                 sha256=hashlib.sha256(data).hexdigest())
    (ROOT/'outputs/round167_inventory_audit.json').write_text(json.dumps(audit,indent=2)+'\n', encoding='utf-8')
    print(json.dumps(audit))

if __name__ == '__main__':
    build()
