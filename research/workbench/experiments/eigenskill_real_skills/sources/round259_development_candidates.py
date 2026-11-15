"""Additional public development contracts; isolated CPU grading only."""
import hashlib
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-integer-ties-even': dict(domain='debugging', cluster='exact-signed-rational-nearest-even',
 task='Repair rounded_ratio(n,d). n is an arbitrary signed integer and d is a positive integer; neither is bool. Return the nearest integer to n/d, resolving exact half ties to the EVEN integer. Use exact arithmetic; inputs may exceed floating-point range. Do not change the signature.',
 buggy='def rounded_ratio(n,d):\n    return round(n/d)\n',
 gold='def rounded_ratio(n,d):\n    q,r=divmod(n,d)\n    return q+int(2*r>d or (2*r==d and q%2!=0))\n',
 mutant='def rounded_ratio(n,d):\n    q,r=divmod(n,d)\n    return q+int(2*r>=d)\n',
 tests='''from fractions import Fraction
for n in list(range(-101,102))+[10**400+1,-10**400-1]:
    for d in range(1,18):
        assert solution.rounded_ratio(n,d)==round(Fraction(n,d))
        assert type(solution.rounded_ratio(n,d)) is int
'''),
 'verify-stratified-success': dict(domain='verification', cluster='per-stratum-rational-acceptance-not-pooled',
 task='Repair accepted(groups,p,q). groups is a list of (successes,trials) integer pairs with 0<=successes<=trials. p,q are integers with q>0 and 0<=p<=q. Return True iff groups is nonempty and EVERY group has trials>0 and success rate >=p/q. A high pooled rate cannot compensate for one failing stratum. Use exact arithmetic for arbitrarily large counts; preserve groups. Return a bool.',
 buggy='def accepted(groups,p,q):\n    return bool(groups) and sum(s for s,t in groups)*q>=sum(t for s,t in groups)*p\n',
 gold='def accepted(groups,p,q):\n    return bool(groups) and all(t>0 and s*q>=t*p for s,t in groups)\n',
 mutant='def accepted(groups,p,q):\n    return bool(groups) and all(t>0 and s*q>t*p for s,t in groups)\n',
 tests='''from itertools import product
from fractions import Fraction
cells=[(s,t) for t in range(4) for s in range(t+1)]
for size in range(3):
    for items in product(cells,repeat=size):
        for p,q in [(0,1),(1,2),(2,3),(1,1)]:
            groups=list(items); saved=list(groups)
            want=bool(groups) and all(t!=0 and Fraction(s,t)>=Fraction(p,q) for s,t in groups)
            assert solution.accepted(groups,p,q) is want and groups==saved
assert solution.accepted([(10**400-1,10**400)],1,1) is False
assert solution.accepted([(10**400,10**400)],1,1) is True
assert solution.accepted([(100,100),(0,1)],1,2) is False
'''),
 'property-bipartite-perfect-matching': dict(domain='property', cluster='accept-all-perfect-matchings-edge-and-bijection',
 task='Repair valid_matching(n,edges,assignment). There are n left and n right nodes, each labeled 0..n-1; n is nonnegative. edges lists permitted (left,right) integer pairs; duplicates allowed. assignment[i] is the chosen right node for left node i. Return a bool: accept EVERY perfect matching using permitted edges, not just the identity assignment; reject repeated, missing, or out-of-range right nodes and any disallowed edge. All values are integers, not bools. Preserve edges and assignment. For n=0 the empty assignment is valid.',
 buggy='def valid_matching(n,edges,assignment):\n    return len(assignment)==n and all((i,r) in edges for i,r in enumerate(assignment))\n',
 gold='def valid_matching(n,edges,assignment):\n    return len(assignment)==n and set(assignment)==set(range(n)) and all((i,r) in edges for i,r in enumerate(assignment))\n',
 mutant='def valid_matching(n,edges,assignment):\n    return assignment==list(range(n)) and all((i,i) in edges for i in range(n))\n',
 tests='''from itertools import product
for n in range(4):
    possible=list(product(range(n),repeat=2))
    for mask in range(1<<len(possible)):
        edges=[e for k,e in enumerate(possible) if mask>>k&1]
        for seq in product(range(n),repeat=n):
            a=list(seq); saved=(list(edges),list(a))
            want=len(set(a))==n and all((i,r) in edges for i,r in enumerate(a))
            assert solution.valid_matching(n,edges,a) is want
            assert (edges,a)==saved
for a in [[],[0],[0,2],[-1,1],[0,1,2]]:
    assert solution.valid_matching(2,[(0,0),(1,1)],a) is False
assert solution.valid_matching(2,[(0,1),(1,0),(1,0)],[1,0]) is True
'''),
 'mcp-local-oneof-selector': dict(domain='mcp', cluster='local-selector-exclusive-branch-validation',
 task='Repair selector_ok(args). This LOCAL tool adapter accepts a dictionary with EXACTLY ONE of these two branches: (1) key "path" exists and its value is a nonempty string; or (2) key "uri" exists and its value is a nonempty string. If both keys exist, reject even if one value is invalid or empty. Other keys are allowed. Missing, empty, None, bool or non-string selectors are invalid. Preserve args and return bool. This is a local exclusive-selector contract, not full JSON Schema or MCP conformance.',
 buggy='def selector_ok(args):\n    return any(isinstance(args.get(k),str) and len(args[k])>0 for k in ("path","uri"))\n',
 gold='def selector_ok(args):\n    keys=[k for k in ("path","uri") if k in args]\n    return len(keys)==1 and isinstance(args[keys[0]],str) and len(args[keys[0]])>0\n',
 mutant='def selector_ok(args):\n    return sum(isinstance(args.get(k),str) and len(args[k])>0 for k in ("path","uri"))==1\n',
 tests='''from itertools import product
missing=object()
values=[missing,None,False,True,0,1,'','x',' ',[],{}]
for p,u in product(values,repeat=2):
    args={'extra':'allowed'}
    if p is not missing: args['path']=p
    if u is not missing: args['uri']=u
    saved=dict(args)
    present=[v for v in [p,u] if v is not missing]
    want=len(present)==1 and isinstance(present[0],str) and present[0]!=''
    assert solution.selector_ok(args) is want and args==saved
'''),
}


def main():
    parent=ROOT/'data/round257_development_acceptance_v4.json'
    before=hashlib.sha256(parent.read_bytes()).hexdigest()
    assert before=='a0ae9ebd86a452c04e507c22efa56b50c1eeda8088df9f3ab64c8cc614b115ab'
    assert not set(CASES)&{t['task'] for t in json.loads(parent.read_text())['tasks']}
    target=ROOT/'outputs/round259_candidate_validation.json'
    folder=ROOT/'data/round259_development_candidates'
    assert not target.exists() and not folder.exists()
    traces=[]
    for name,c in CASES.items():
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            traces.append(dict(task=name,variant=variant,result=result))
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
    assert hashlib.sha256(parent.read_bytes()).hexdigest()==before
    folder.mkdir()
    for name,c in CASES.items():
        d=folder/name;d.mkdir()
        for filename,content in [('TASK.md',c['task']+'\n'),('solution.py',c['buggy']),('tests.py',test_source(c))]:
            (d/filename).write_text(content,encoding='utf-8')
    payload=dict(executions=12,reference_passes=4,negative_rejections=8,model_generations=0,
                 authored_candidates=90,integrated_future_tasks=86,live_tasks=78,
                 parent_sha256=before,independent_review=False,traces=traces)
    target.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in payload.items() if k!='traces'}),flush=True)


if __name__=='__main__':main()
