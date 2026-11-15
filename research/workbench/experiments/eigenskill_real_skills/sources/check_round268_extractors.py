"""Boundary checks only; does not modify frozen generation protocol or scores."""
import json
from round268_protocol_calibration import extract, ROOT

cases = {
    'raw': ('def f():\n    return 1\n', True, True),
    'single_fence': ('```python\ndef f():\n    return 1\n```', True, True),
    'outside_explanation': ('Explanation\n```python\ndef f():\n    return 1\n```\nDone', False, True),
    'multiple_blocks': ('```python\nx=1\n```\n```python\ny=2\n```', False, False),
    'incomplete_block': ('```python\nx=1', False, False),
    'forbidden_import': ('import os', False, False),
    'literal_backticks_known_edge': ('x="```"\n', True, False),
}
rows=[]
for name,(raw,strict,canonical) in cases.items():
    for interface,expected in [('strict',strict),('canonical',canonical)]:
        try:
            extract(raw,interface)
            accepted=True
        except (ValueError,SyntaxError):
            accepted=False
        assert accepted == expected, (name,interface,accepted)
        rows.append(dict(case=name,interface=interface,accepted=accepted,expected=expected))
(ROOT/'outputs/round268_extractor_boundaries.json').write_text(json.dumps(rows,indent=2))
print('14 boundary observations matched expectations; known literal-backtick limitation retained.')
