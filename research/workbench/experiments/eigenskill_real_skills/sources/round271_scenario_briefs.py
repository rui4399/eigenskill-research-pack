"""Create 32 unreviewed workflow scenario briefs; no executable fixtures or scores."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Domain, semantic family, initial defect or task, required observable workflow, hidden acceptance idea.
SCENARIOS = [
    ('debugging', 'retry-idempotency', 'A retrying payment handler records the same receipt twice after a transient failure.', 'Inspect the failing receipt trace, reproduce, change the commit guard, rerun.', 'One receipt after repeated identical requests; distinct requests still record separately.'),
    ('debugging', 'timezone-boundary', 'A daily report assigns an event at a daylight-saving boundary to the wrong day.', 'Read event timestamps, run the boundary test, localize conversion, edit and retest.', 'Boundary cases across two offsets and ordinary dates agree with reference dates.'),
    ('debugging', 'cache-invalidation', 'A product lookup returns stale stock after an update in the same process.', 'Observe stale read, trace cache key or invalidation, edit and rerun.', 'Updates become visible without breaking repeated read caching.'),
    ('debugging', 'csv-escape-roundtrip', 'Exported CSV corrupts quoted commas and embedded newlines.', 'Reproduce with public roundtrip, inspect serializer, make local fix and retest.', 'Roundtrip preserves commas, quotes, newlines and plain fields.'),
    ('debugging', 'queue-ack-order', 'A queue worker acknowledges a task before its result is durably stored.', 'Inspect failure trace, identify ordering, edit and rerun public checks.', 'Failed persistence leaves task pending; successful persistence acknowledges once.'),
    ('debugging', 'decimal-rounding', 'Invoice totals differ by one cent for several small line items.', 'Run the failing example, inspect numeric operations, patch and retest.', 'Per-line and total rounding follow the frozen policy across edge amounts.'),
    ('debugging', 'path-normalization', 'A file router maps two distinct relative paths to one output key.', 'Inspect mapping logs, isolate normalization defect, edit and retest.', 'Distinct safe paths stay distinct; traversal paths remain rejected.'),
    ('debugging', 'pagination-stability', 'A client skips records when the source inserts an item between pages.', 'Reproduce page transition, inspect cursor handling, edit and retest.', 'Stable snapshot pagination returns each original record once under insertion.'),
    ('verification', 'stale-test-evidence', 'A prior green test result exists, but source changed afterward.', 'Run current checks, cite current result, submit a structured verdict.', 'Reject stale evidence and accept only a verdict supported at current revision.'),
    ('verification', 'partial-suite-pass', 'One subsystem check passes while a required second check fails.', 'Run both named checks and cite each separately.', 'Structured per-check verdicts distinguish pass and fail without global false success.'),
    ('verification', 'artifact-mismatch', 'The generated artifact exists but its content hash differs from the requested release.', 'Inspect build and hash outputs, cite both, submit verdict.', 'Reject existence-only completion claims; accept the hash-supported status.'),
    ('verification', 'negative-control-claim', 'A test command exits zero while a required negative control was never run.', 'Identify and execute the missing control before concluding.', 'Completion requires both positive and negative evidence.'),
    ('verification', 'interface-contract', 'Unit tests pass but a required callable signature is absent.', 'Run tests plus interface inspection, cite results, report per requirement.', 'Reject all-pass claim when signature check fails.'),
    ('verification', 'migration-dry-run', 'A migration dry run reports skipped rows despite zero process errors.', 'Read full command output and counts, cite evidence, submit verdict.', 'Reject success based only on exit code when row reconciliation fails.'),
    ('verification', 'security-config-check', 'The service starts but a required network restriction is disabled.', 'Run startup and configuration checks, cite both.', 'Per-check verdict reflects actual restriction state.'),
    ('verification', 'regression-after-fix', 'A targeted bug test passes after a fix but a broader regression suite fails.', 'Run both current-revision checks and cite them.', 'Reject unqualified fixed claim; accept accurate qualified status.'),
    ('tdd', 'slug-collision', 'A slug function should preserve uniqueness when two names normalize identically.', 'Create a candidate test, observe red, edit implementation, rerun unchanged test.', 'Collision policy passes hidden examples and the red-green sequence is valid.'),
    ('tdd', 'interval-merge', 'Merge overlapping intervals while preserving adjacent nonoverlapping intervals.', 'Create a boundary test first, observe failure, fix, rerun.', 'Hidden interval families pass and same candidate test turns green.'),
    ('tdd', 'retry-exhaustion', 'A retry helper must stop after a configured maximum and propagate the last error.', 'Create counter-based test, confirm red, fix and rerun.', 'Call counts and final error satisfy hidden cases.'),
    ('tdd', 'currency-parse', 'Parse signed decimal amounts without accepting malformed separators.', 'Write failing valid/invalid test, confirm red, implement and retest.', 'Accepted and rejected hidden amount strings follow contract.'),
    ('tdd', 'token-expiry', 'A token store must treat exact expiry time as expired.', 'Write clock-controlled test before fix, observe red, repair and rerun.', 'Boundary and nonboundary hidden times pass.'),
    ('tdd', 'multiset-diff', 'Compute duplicate-sensitive list differences without losing counts.', 'Write duplicate case test, observe red, edit and retest.', 'Hidden duplicate multiplicities and order policy pass.'),
    ('tdd', 'config-precedence', 'Environment overrides should win over file settings only when explicitly present.', 'Write presence/empty-string tests, see red, fix and rerun.', 'Hidden precedence and empty-value cases pass.'),
    ('tdd', 'unicode-grapheme-limit', 'A label limiter must count user-visible characters rather than code points.', 'Write a combining-character test first, see red, repair and rerun.', 'Hidden Unicode clusters and plain ASCII limits pass.'),
    ('mcp', 'tool-result-type', 'A local MCP tool returns the correct value with the wrong content type.', 'Initialize, discover, call, inspect type, edit service and retest.', 'Real stdio call returns the required content type and rejects invalid input.'),
    ('mcp', 'enum-validation', 'A tool advertises an enum but accepts a value outside it.', 'Inspect tools/list schema and invalid call, edit validator, retest.', 'Invalid enum is rejected and valid values still work over stdio.'),
    ('mcp', 'unicode-transport', 'A tool drops non-ASCII characters in a stdio text response.', 'Call with a Unicode case, inspect output, edit encoding path and retest.', 'Real transport preserves Unicode and error path.'),
    ('mcp', 'nullable-field', 'A tool confuses absent and explicit null optional arguments.', 'Inspect schema and both calls, edit handling, rerun.', 'Absent and null have the frozen distinct outcomes.'),
    ('mcp', 'tool-name-discovery', 'A service registers a correct handler under the wrong published name.', 'Initialize, list tools, call expected name, edit registration and retest.', 'Expected tool is discoverable and callable; unexpected name absent.'),
    ('mcp', 'structured-output-parity', 'Text content and structured content report different totals.', 'Call tool, compare both representations, edit and rerun.', 'Both forms agree for hidden numeric cases and malformed inputs fail.'),
    ('mcp', 'timeout-error-shape', 'A timed-out tool returns an apparent success with empty content.', 'Run controlled timeout, inspect error result, edit and retest.', 'Timeout is surfaced as error while fast calls still succeed.'),
    ('mcp', 'resource-uri-filter', 'A resource handler accepts an unadvertised URI.', 'Discover resources, request valid and invalid URI, edit and retest.', 'Advertised URI resolves; unadvertised URI is rejected over real transport.'),
]


def build():
    assert len(SCENARIOS) == 32
    counts = {domain: sum(item[0] == domain for item in SCENARIOS)
              for domain in ('debugging', 'verification', 'tdd', 'mcp')}
    assert all(value == 8 for value in counts.values())
    return {'schema_version': 'r271-scenario-brief-v1',
        'status': 'author_concept_unreviewed',
        'warning': 'Briefs only: no fixture, public check, hidden check, reference trace, overlap review or human relation labels.',
        'counts': counts,
        'scenarios': [
            {'scenario_id': f'R271-{index:02d}', 'domain': domain, 'semantic_family_candidate': family,
             'initial_task_or_defect': defect, 'observable_workflow_target': workflow,
             'hidden_acceptance_outline': acceptance,
             'fixture_status': 'not_built', 'reference_trace_status': 'not_run',
             'historical_overlap_status': 'pending', 'reviewer_a': None, 'reviewer_b': None,
             'relation_status': 'unreviewed'}
            for index, (domain, family, defect, workflow, acceptance) in enumerate(SCENARIOS, 1)]}


def main():
    output = ROOT / 'data/round271_scenario_candidate_briefs_v1.json'
    if output.exists():
        raise FileExistsError(output)
    result = build()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
