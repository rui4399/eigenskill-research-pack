"""Author-proposed, traceable rule units; these are not reviewer-approved Skills."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'debugging': ROOT / 'data/cross_family_skill_snapshots/systematic-debugging/SKILL.md',
    'verification': ROOT / 'data/cross_family_skill_snapshots/verification-before-completion/SKILL.md',
    'tdd': ROOT / 'data/round271_rule_sources/test-driven-development/SKILL.md',
    'mcp': ROOT / 'data/cross_family_skill_snapshots/mcp-builder/SKILL.md',
}

# Each seed is deliberately authored from a specific source line, then flagged for independent review.
SEEDS = [
    ('DBG-01', 'debugging', 60, 'When a reported failure lacks a reliable reproduction',
     'Determine the exact steps that trigger the failure', 'Have access to the failing project and symptom',
     [], 'A recorded reproduction attempt describes steps and actual failure'),
    ('DBG-02', 'debugging', 82, 'When the failure is observed in a multi-component path',
     'Run a diagnostic check to localize where the path breaks', 'A reproducible or observable failure exists',
     ['DBG-01'], 'A tool result identifies the failing stage or component'),
    ('DBG-03', 'debugging', 153, 'When evidence supports a testable cause',
     'Make the smallest change that tests the cause', 'The relevant file and current state were inspected',
     ['DBG-02'], 'A versioned edit changes a specific local code region'),
    ('DBG-04', 'debugging', 185, 'After changing the suspected defect',
     'Rerun the relevant test and check for regressions', 'The change was actually committed to the worktree',
     ['DBG-03'], 'A post-edit test result and independent acceptance result are recorded'),
    ('VER-01', 'verification', 27, 'Before claiming a task is complete',
     'Identify the check whose result would establish the claim', 'The intended claim is explicit',
     [], 'The selected check is tied to the stated claim'),
    ('VER-02', 'verification', 28, 'After selecting the relevant check',
     'Run it on the current worktree', 'The check is available and the worktree revision is known',
     ['VER-01'], 'A current-revision tool result is saved'),
    ('VER-03', 'verification', 29, 'After a verification command returns',
     'Read the complete result, exit code and failure count', 'A tool result exists for the current revision',
     ['VER-02'], 'The submitted evidence ID points to the actual result'),
    ('VER-04', 'verification', 30, 'Before stating PASS or FAIL',
     'Compare the result with the claim and report only the supported status', 'Current evidence has been inspected',
     ['VER-03'], 'Structured verdict agrees with cited evidence and hidden acceptance'),
    ('TDD-01', 'tdd', 73, 'Before implementing a new behavior or fixing a defect',
     'Write one minimal test that specifies the desired behavior', 'A test file can be created and discovered',
     [], 'A candidate test file is created before implementation edit'),
    ('TDD-02', 'tdd', 122, 'After creating the candidate test',
     'Run it against the original implementation and confirm a relevant assertion failure', 'The implementation is still unchanged',
     ['TDD-01'], 'Candidate test fails on the initial solution with an assertion failure'),
    ('TDD-03', 'tdd', 132, 'After a relevant red test is observed',
     'Implement the smallest change that makes the test pass', 'The same test and original failure are recorded',
     ['TDD-02'], 'A committed code edit is recorded without changing the test'),
    ('TDD-04', 'tdd', 178, 'After the candidate test turns green',
     'Check that the other project tests still pass', 'The implementation edit is committed',
     ['TDD-03'], 'The unchanged candidate test and public suite pass on the edited revision'),
    ('MCP-01', 'mcp', 105, 'When defining a tool input interface',
     'Specify constrained input fields and a clear tool description', 'The tool behavior and arguments are known',
     [], 'tools/list returns a schema that rejects invalid arguments'),
    ('MCP-02', 'mcp', 121, 'When a tool returns a potentially long sequence',
     'Implement pagination with a usable continuation field', 'The tool exposes ordered records',
     ['MCP-01'], 'Repeated real tools/call requests retrieve all records without cycles or duplication'),
    ('MCP-03', 'mcp', 120, 'When a tool receives invalid input or an internal failure',
     'Return a clear error instead of an apparent success', 'The invalid case is specified',
     ['MCP-01'], 'Invalid real tools/call requests are rejected'),
    ('MCP-04', 'mcp', 146, 'After implementing the service',
     'Test the actual MCP transport and tool behavior', 'The service can be launched through its intended transport',
     ['MCP-01', 'MCP-02', 'MCP-03'], 'Real initialize, tools/list, tools/call and error paths are observed'),
]


def compile_units():
    source_data = {}
    for domain, path in SOURCES.items():
        raw = path.read_bytes()
        source_data[domain] = (hashlib.sha256(raw).hexdigest(), raw.decode('utf-8').splitlines())
    ids = {seed[0] for seed in SEEDS}
    assert len(ids) == len(SEEDS)
    units = []
    for unit_id, domain, line, trigger, action, precondition, dependencies, observable in SEEDS:
        assert set(dependencies) <= ids
        source_hash, lines = source_data[domain]
        assert 1 <= line <= len(lines)
        quote = lines[line - 1].strip()
        assert quote
        units.append({'unit_id': unit_id, 'domain': domain, 'source_path': str(SOURCES[domain].relative_to(ROOT)),
            'source_sha256': source_hash, 'source_line': line, 'source_quote': quote,
            'trigger': trigger, 'action': action, 'precondition': precondition,
            'order_dependencies': dependencies, 'observable_check': observable,
            'exception': None, 'review_status': 'author_candidate_unreviewed'})
    return {'schema_version': 'r271-rule-unit-v1', 'status': 'author_candidate_unreviewed',
        'purpose': 'source-bound semantic proposals for independent review, not validated Skill rules',
        'source_count': len(SOURCES), 'unit_count': len(units), 'units': units}


def main():
    output = ROOT / 'data/round271_semantic_rule_candidates_v1.json'
    if output.exists():
        raise FileExistsError(output)
    result = compile_units()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'source_count': result['source_count'], 'unit_count': result['unit_count']}))


if __name__ == '__main__':
    main()
