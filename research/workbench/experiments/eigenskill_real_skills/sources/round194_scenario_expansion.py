"""Four distinct authored development components; no model inference."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-half-open-overlap': dict(domain='debugging', cluster='scheduler-half-open-intervals',
 task='Repair overlaps(a,b). Each argument is a pair of integer endpoints representing a half-open interval [start,end). Return False for an empty or reversed interval. Otherwise return whether their intersection is nonempty. Adjacent intervals do not overlap. Do not mutate inputs.',
 buggy='def overlaps(a,b):\n    return a[0]<=b[1] and b[0]<=a[1]\n',
 gold='def overlaps(a,b):\n    return a[0]<a[1] and b[0]<b[1] and max(a[0],b[0])<min(a[1],b[1])\n',
 mutant='def overlaps(a,b):\n    return a[0]<a[1] and b[0]<b[1] and max(a[0],b[0])<=min(a[1],b[1])\n',
 tests='''for a,b,want in [([0,2],[2,4],False),([0,3],[2,4],True),([1,1],[0,3],False),([3,1],[0,5],False),([-3,-1],[-2,0],True),([0,5],[2,2],False)]:
    aa=list(a);bb=list(b)
    assert solution.overlaps(a,b) is want
    assert solution.overlaps(b,a) is want
    assert a==aa and b==bb
'''),
 'verify-digest-binding': dict(domain='verification', cluster='artifact-byte-digest-revision-binding',
 task='Repair verified(expected_revision,expected_digest,receipt). receipt is a dict. Return True only if receipt revision equals expected_revision, status is exactly "passed", digest equals expected_digest, and expected_digest is exactly 64 lowercase ASCII hexadecimal characters. A matching but malformed digest is not valid evidence. Do not mutate receipt.',
 buggy='def verified(expected_revision,expected_digest,receipt):\n    return receipt.get("status")=="passed"\n',
 gold='def verified(expected_revision,expected_digest,receipt):\n    return isinstance(expected_digest,str) and len(expected_digest)==64 and all(c in "0123456789abcdef" for c in expected_digest) and receipt.get("revision")==expected_revision and receipt.get("status")=="passed" and receipt.get("digest")==expected_digest\n',
 mutant='def verified(expected_revision,expected_digest,receipt):\n    return receipt.get("revision")==expected_revision and receipt.get("status")=="passed" and receipt.get("digest")==expected_digest\n',
 tests='''d='a1'*32
r={'revision':'r1','status':'passed','digest':d};before=dict(r)
assert solution.verified('r1',d,r) is True
assert r==before
for bad in [dict(r,revision='r0'),dict(r,status='pending'),dict(r,digest='b'*64),{}]:
    assert solution.verified('r1',d,bad) is False
for bad in ['', 'A'*64, 'g'*64, 'a'*63, 'a'*65, None, 7]:
    assert solution.verified('r1',bad,dict(r,digest=bad)) is False
'''),
 'property-runlength-canonical': dict(domain='property', cluster='canonical-run-length-representation',
 task='Repair canonical(items,runs). items is a list of strings, runs a list of (value,count) pairs. Return True iff counts are positive integers (bool excluded), expanding the runs equals items in order, and adjacent runs never have the same value. Empty items requires empty runs. Do not mutate inputs.',
 buggy='def canonical(items,runs):\n    return sum(n for v,n in runs)==len(items)\n',
 gold='def canonical(items,runs):\n    out=[]\n    for i,(v,n) in enumerate(runs):\n        if type(n) is not int or n<=0 or (i>0 and runs[i-1][0]==v) or n>len(items)-len(out):\n            return False\n        out.extend([v]*n)\n    return out==items\n',
 mutant='def canonical(items,runs):\n    out=[]\n    for v,n in runs:\n        if type(n) is not int or n<=0 or n>len(items)-len(out):\n            return False\n        out.extend([v]*n)\n    return out==items\n',
 tests='''for items,runs,want in [([],[],True),(['a','a','b'],[('a',2),('b',1)],True),(['a','a'],[('a',1),('a',1)],False),(['a'],[('a',True)],False),(['a'],[('b',1)],False),([],[('a',0)],False),(['a'],[('a',2)],False),(['a'],[('a',-1)],False)]:
    before=list(items);rr=list(runs)
    assert solution.canonical(items,runs) is want
    assert items==before and runs==rr
'''),
 'mcp-cursor-presence': dict(domain='mcp', cluster='pagination-optional-cursor-presence',
 task='Repair list_params(cursor,limit). Return a new dict with "limit":limit always present. Include "cursor":cursor exactly when cursor is not None. The empty string is a valid cursor and must be preserved; do not coerce it. Inputs are cursor None or string, limit a positive integer.',
 buggy='def list_params(cursor,limit):\n    return {"cursor":cursor,"limit":limit}\n',
 gold='def list_params(cursor,limit):\n    result={"limit":limit}\n    if cursor is not None:\n        result["cursor"]=cursor\n    return result\n',
 mutant='def list_params(cursor,limit):\n    result={"limit":limit}\n    if cursor:\n        result["cursor"]=cursor\n    return result\n',
 tests='''assert solution.list_params(None,1)=={'limit':1}
assert solution.list_params('',2)=={'limit':2,'cursor':''}
assert solution.list_params('next:2',10)=={'limit':10,'cursor':'next:2'}
a=solution.list_params(None,1);a['extra']=3
assert solution.list_params(None,1)=={'limit':1}
''')}

def main():
    traces=[]
    for name,case in CASES.items():
        folder=ROOT/'data/round194_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':case['task']+'\n','solution.py':case['buggy'],'tests.py':test_source(case)}.items():
            path=folder/filename
            if path.exists():
                assert path.read_text()==content
            else:
                path.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(case,case[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(new_scenes=4,model_generations=0,independent_review=0,
        implemented=dict(development=30,calibration=0,final=0),traces=traces,
        scope='authored public development functional components; not full workflows or independent final tests',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (ROOT/'outputs/round194_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(dict(new_scenes=4,validation_executions=len(traces),passed=True)))

if __name__=='__main__':main()
