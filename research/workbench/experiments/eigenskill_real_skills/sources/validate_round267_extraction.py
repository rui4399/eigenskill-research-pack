"""Check strict extraction parity without importing historical GPU module."""
import ast,json,re,hashlib
from pathlib import Path
from round267_protocol_calibration import ROOT,extract
old=ROOT/'sources/round179_project_repair.py'
tree=ast.parse(old.read_text())
func=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='extract')
namespace={'ast':ast,'re':re}
exec(compile(ast.Module(body=[func],type_ignores=[]),str(old),'exec'),namespace)
def outcome(fn,text):
    try:return ('accepted',fn(text))
    except (ValueError,SyntaxError):return ('rejected',None)
raws=[json.loads(line)['raw_output'] for line in (ROOT/'outputs/round251_OLMo-2-0425-1B-Instruct_acceptance_behavior.jsonl').read_text().splitlines()]
raws+=['x=1','```python\nx=1\n```','Explanation\n```python\nx=1\n```\nDone','```python\nx=1','import os','open("a")','x.__class__','from math import sqrt','import math']
for raw in raws:assert outcome(namespace['extract'],raw)==outcome(lambda t:extract(t,'strict'),raw)
assert outcome(lambda t:extract(t,'canonical'),'Explanation\n```python\nx=1\n```\nDone')[0]=='accepted'
assert outcome(lambda t:extract(t,'strict'),'Explanation\n```python\nx=1\n```\nDone')[0]=='rejected'
result=dict(strict_parity_cases=len(raws),mismatches=0,generated_code_executions=0,historical_source_sha256=hashlib.sha256(old.read_bytes()).hexdigest())
(ROOT/'outputs/round267_extraction_parity.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
