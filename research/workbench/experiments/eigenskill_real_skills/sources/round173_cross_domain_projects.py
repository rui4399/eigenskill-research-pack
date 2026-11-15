"""Cross-domain development fixtures. Handwritten oracles, not model results."""
import hashlib
import json
import tempfile
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round172_isolated_python import execute

CASES = {
 'verify-artifact-revision': dict(domain='verification', cluster='artifact-provenance',
  task='Implement can_complete(revision, evidence). Return True only when evidence has the same revision, exit_code equal to 0, and a nonempty artifact_sha256. Missing fields mean incomplete. A successful older run is insufficient.',
  buggy='def can_complete(revision, evidence):\n    return evidence.get("exit_code") == 0\n',
  gold='def can_complete(revision, evidence):\n    return evidence.get("revision") == revision and evidence.get("exit_code") == 0 and bool(evidence.get("artifact_sha256"))\n',
  mutant='def can_complete(revision, evidence):\n    return evidence.get("revision") == revision\n',
  tests='''assert solution.can_complete('r2', {'revision':'r2','exit_code':0,'artifact_sha256':'abc'}) is True
assert solution.can_complete('r2', {'revision':'r1','exit_code':0,'artifact_sha256':'abc'}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':1,'artifact_sha256':'abc'}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':0}) is False
assert solution.can_complete('r2', {}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':0,'artifact_sha256':''}) is False
'''),
 'verify-suite-coverage': dict(domain='verification', cluster='required-check-coverage',
  task='Implement verified(required, runs). required is a list of unique check names. runs is chronological evidence with name and exit_code. Every required check must have a latest run with exit_code 0; unrelated checks do not count. Empty required is satisfied.',
  buggy='def verified(required, runs):\n    return all(r["exit_code"] == 0 for r in runs)\n',
  gold='def verified(required, runs):\n    latest = {r["name"]:r["exit_code"] for r in runs}\n    return all(name in latest and latest[name] == 0 for name in required)\n',
  mutant='def verified(required, runs):\n    return all(any(r["name"] == n and r["exit_code"] == 0 for r in runs) for n in required)\n',
  tests='''assert solution.verified(['unit'], []) is False
assert solution.verified(['unit'], [{'name':'other','exit_code':0}]) is False
assert solution.verified(['unit'], [{'name':'unit','exit_code':0}]) is True
assert solution.verified(['unit'], [{'name':'unit','exit_code':0},{'name':'unit','exit_code':1}]) is False
assert solution.verified(['unit'], [{'name':'unit','exit_code':1},{'name':'unit','exit_code':0}]) is True
assert solution.verified(['unit'], [{'name':'other','exit_code':1},{'name':'unit','exit_code':0}]) is True
assert solution.verified([], []) is True
assert solution.verified(['unit','integration'], [{'name':'unit','exit_code':0}]) is False
'''),
 'property-sort-oracle': dict(domain='property', cluster='sort-property-strength',
  task='Implement valid_sort(original, result), a property oracle for a sorting implementation. Accept exactly results that are nondecreasing and preserve all original elements with multiplicities. Inputs contain integers. Do not mutate inputs.',
  buggy='def valid_sort(original, result):\n    return result == sorted(result)\n',
  gold='from collections import Counter\ndef valid_sort(original, result):\n    return result == sorted(result) and Counter(original) == Counter(result)\n',
  mutant='def valid_sort(original, result):\n    return set(original) == set(result) and result == sorted(result)\n',
  tests='''assert solution.valid_sort([3,1,1], [1,1,3]) is True
assert solution.valid_sort([3,1,1], [1,3]) is False
assert solution.valid_sort([3,1,1], [1,3,3]) is False
assert solution.valid_sort([1,2], [2,1]) is False
assert solution.valid_sort([1], []) is False
assert solution.valid_sort([], []) is True
a=[2,1]; b=[1,2]; solution.valid_sort(a,b); assert a == [2,1] and b == [1,2]
'''),
 'property-partition-oracle': dict(domain='property', cluster='partition-property-strength',
  task='Implement valid_partition(original, yes, no, threshold). A correct partition preserves the complete multiset of original integers; every yes element is >= threshold, every no element is < threshold. Order within groups is irrelevant.',
  buggy='def valid_partition(original, yes, no, threshold):\n    return len(original) == len(yes) + len(no)\n',
  gold='from collections import Counter\ndef valid_partition(original, yes, no, threshold):\n    return Counter(original) == Counter(yes + no) and all(x >= threshold for x in yes) and all(x < threshold for x in no)\n',
  mutant='from collections import Counter\ndef valid_partition(original, yes, no, threshold):\n    return Counter(original) == Counter(yes + no)\n',
  tests='''assert solution.valid_partition([1,3,3], [3,3], [1], 3) is True
assert solution.valid_partition([1,3,3], [1,3], [3], 3) is False
assert solution.valid_partition([1,3,3], [3], [1], 3) is False
assert solution.valid_partition([1,3,3], [3,4], [1], 3) is False
assert solution.valid_partition([], [], [], 0) is True
assert solution.valid_partition([-1,0,1], [0,1], [-1], 0) is True
'''),
 'mcp-pagination-envelope': dict(domain='mcp', cluster='tool-pagination-contract',
  task='Implement tool_result(items, next_cursor=None). Return an MCP-style result dict with content: one text block whose text is a JSON encoding of {items: items, next_cursor: next_cursor}, and isError: False. Preserve JSON types and Unicode. Do not return a bare Python repr.',
  buggy='def tool_result(items, next_cursor=None):\n    return {"content": str(items)}\n',
  gold='import json\ndef tool_result(items, next_cursor=None):\n    return {"content":[{"type":"text","text":json.dumps({"items":items,"next_cursor":next_cursor},ensure_ascii=False)}],"isError":False}\n',
  mutant='import json\ndef tool_result(items, next_cursor=None):\n    return {"content":[{"type":"text","text":json.dumps({"items":items,"next_cursor":None})}],"isError":False}\n',
  tests='''import json
for items, cursor in [([],None), ([{'name':'雪','enabled':True}], 'page-2'), ([1,None], '')]:
    result=solution.tool_result(items,cursor)
    assert result['isError'] is False
    assert isinstance(result['content'],list) and len(result['content']) == 1
    block=result['content'][0]; assert block['type'] == 'text' and isinstance(block['text'],str)
    assert json.loads(block['text']) == {'items':items,'next_cursor':cursor}
'''),
 'mcp-argument-validation': dict(domain='mcp', cluster='tool-schema-boundary',
  task='Implement valid_args(args). Accept exactly a dict containing required query (nonempty string) and optional limit (integer 1..100, default 10). Reject unknown keys, booleans as limit, non-dicts, and missing query. Return bool without raising.',
  buggy='def valid_args(args):\n    return bool(args.get("query"))\n',
  gold='def valid_args(args):\n    if not isinstance(args, dict) or set(args) - {"query","limit"}:\n        return False\n    q=args.get("query"); n=args.get("limit",10)\n    return isinstance(q,str) and len(q)>0 and type(n) is int and 1 <= n <= 100\n',
  mutant='def valid_args(args):\n    return isinstance(args,dict) and isinstance(args.get("query"),str) and bool(args["query"]) and isinstance(args.get("limit",10),int) and 1 <= args.get("limit",10) <= 100\n',
  tests='''for args in [{'query':'a'}, {'query':'雪','limit':1}, {'query':'a','limit':100}]:
    assert solution.valid_args(args) is True
for args in [None, [], {}, {'query':''}, {'query':1}, {'query':'a','limit':True}, {'query':'a','limit':0}, {'query':'a','limit':101}, {'query':'a','limit':1.0}, {'query':'a','extra':1}]:
    assert solution.valid_args(args) is False, args
''')}

def main():
    dest=ROOT/'data'/'round173_cross_domain_projects'
    traces=[]; inventory=[]
    for name, case in CASES.items():
        project=dest/name; project.mkdir(parents=True,exist_ok=True)
        contents={'solution.py':case['buggy'],'tests.py':test_source(case),'TASK.md':case['task']+'\n'}
        for filename, content in contents.items():
            path=project/filename
            if path.exists() and path.read_text()!=content:
                raise RuntimeError(f'refuse changed fixture {path}')
            path.write_text(content)
        inventory.append(dict(task=name,domain=case['domain'],cluster=case['cluster'],split='development',
            independently_reviewed=False,relation_review='pending',
            hashes={f:hashlib.sha256(c.encode()).hexdigest() for f,c in contents.items()}))
        for variant in ('buggy','gold','mutant'):
            with tempfile.TemporaryDirectory(prefix='r173-') as folder:
                p=Path(folder); (p/'solution.py').write_text(case[variant]); (p/'tests.py').write_text(test_source(case))
                result=execute(p)
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,**result))
    report=dict(runnable_projects=len(CASES),checks_passed=len(traces),model_generations=0,
                independent_reviewed=0,inventory=inventory,traces=traces,
                limitations='Authored development fixtures, not external benchmark or final test. MCP-style contracts, not a live MCP transport.')
    (ROOT/'outputs'/'round173_cross_domain_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('inventory','traces')}))

if __name__=='__main__':main()
