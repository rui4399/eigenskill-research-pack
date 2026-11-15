"""Read-only post-hoc syntax diagnostic; never regrade or execute submissions."""
import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = (root / 'outputs/round251_OLMo-2-0425-1B-Instruct_acceptance_behavior.jsonl').read_bytes()
# Capture only complete lines from an actively appended file.
prefix = raw[:raw.rfind(b'\n') + 1]
rows = [json.loads(line) for line in prefix.splitlines()]
counts = Counter()
for row in rows:
    if row['execution'] is not None:
        counts['frozen_execution_present'] += 1
        continue
    text = row['raw_output']
    fences = list(re.finditer(r'```(?:python)?\s*\n(.*?)\n```', text, re.S))
    if len(fences) != 1:
        counts['rejected_zero_or_multiple_complete_fences'] += 1
        continue
    match = fences[0]
    surrounding = bool(text[:match.start()].strip() or text[match.end():].strip())
    try:
        ast.parse(match.group(1))
    except SyntaxError:
        counts['rejected_single_fence_syntax_invalid'] += 1
    else:
        counts['rejected_single_fence_syntax_valid_surrounding_text' if surrounding
               else 'rejected_single_fence_syntax_valid_no_surrounding_text'] += 1
result = dict(model='OLMo-2-0425-1B-Instruct', captured_records=len(rows),
              captured_bytes=len(prefix), captured_sha256=hashlib.sha256(prefix).hexdigest(),
              counts=dict(counts), actual_execution_calls=0,
              scope='Post-hoc syntax only. Valid AST is not safe execution or task correctness. Frozen scores unchanged.')
assert sum(counts.values()) == len(rows)
out = root / f'outputs/r251_olmo_format_diagnostic_{len(rows)}.json'
with out.open('x', encoding='utf-8') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result))
