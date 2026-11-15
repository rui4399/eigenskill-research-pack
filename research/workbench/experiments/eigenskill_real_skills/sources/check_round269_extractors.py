"""Canonical v4 parser regression, before model generation."""
import json
from round269_protocol_calibration import extract,ROOT
cases={
 'raw':('def f():\n    return 1\n',True,True),
 'literal_triple_backtick':('x="```"\n',True,True),
 'fence':('```python\ndef f():\n    return 1\n```',True,True),
 'fence_explanation':('About this code\n```python\ndef f():\n    return 1\n```\nDone',False,True),
 'multiple_blocks':('```python\nx=1\n```\n```python\ny=2\n```',False,False),
 'incomplete_block':('```python\nx=1',False,False),
 'invalid_source':('def f(:\n  pass',False,False),
 'forbidden_import':('import os',False,False),
 'fenced_forbidden':('Note\n```python\nimport os\n```',False,False),
}
rows=[]
for name,(raw,s,c) in cases.items():
    for interface,expected in [('strict',s),('canonical',c)]:
        try:extract(raw,interface);accepted=True
        except (ValueError,SyntaxError):accepted=False
        assert accepted==expected,(name,interface,accepted)
        rows.append(dict(case=name,interface=interface,accepted=accepted))
(ROOT/'outputs/round269_parser_regression.json').write_text(json.dumps(rows,indent=2))
print(len(rows),'checks passed')
