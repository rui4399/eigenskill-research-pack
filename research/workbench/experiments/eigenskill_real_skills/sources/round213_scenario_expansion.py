"""New development contracts, validated with the frozen isolated grader."""
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-lru-promotion': dict(domain='debugging',cluster='lru-hit-promotion-eviction-order',
 task='Repair touch(order,key,capacity). order lists unique cache keys oldest first, capacity is positive, and len(order)<=capacity. Return a new oldest-first list after accessing key. A hit promotes it to newest; a miss appends it and evicts oldest if needed. Do not mutate order.',
 buggy='def touch(order,key,capacity):\n    return list(order) if key in order else (order+[key])[-capacity:]\n',
 gold='def touch(order,key,capacity):\n    return ([x for x in order if x!=key]+[key])[-capacity:]\n',
 mutant='def touch(order,key,capacity):\n    return ([key]+[x for x in order if x!=key])[:capacity]\n',
 tests='for xs,k,c,w in [([],"a",2,["a"]),(["a","b"],"a",2,["b","a"]),(["a","b"],"c",2,["b","c"]),(["a"],"a",1,["a"]),(["a"],"b",3,["a","b"])]:\n    before=list(xs)\n    assert solution.touch(xs,k,c)==w and xs==before\n'),
 'verify-relative-tolerance': dict(domain='verification',cluster='numerical-completion-absolute-relative-tolerance',
 task='Repair accepted(actual,expected,atol,rtol). Inputs are finite real numbers; tolerances are nonnegative. Return bool whether abs(actual-expected)<=max(atol,rtol*abs(expected)). Equality passes. This local numerical acceptance contract uses expected as reference, not actual.',
 buggy='def accepted(actual,expected,atol,rtol):\n    return abs(actual-expected)<=atol\n',
 gold='def accepted(actual,expected,atol,rtol):\n    return abs(actual-expected)<=max(atol,rtol*abs(expected))\n',
 mutant='def accepted(actual,expected,atol,rtol):\n    return abs(actual-expected)<=max(atol,rtol*abs(actual))\n',
 tests='for a,e,at,rt,w in [(105,100,1,.05,True),(106,100,1,.05,False),(0,0,0,0,True),(.1,0,.1,0,True),(2,1,0,.5,False),(-105,-100,0,.05,True)]:\n    assert solution.accepted(a,e,at,rt) is w\n'),
 'property-permutation-inverse': dict(domain='property',cluster='permutation-inverse-composition-identity',
 task='Repair inverse(p). p is a permutation of integers 0..len(p)-1. Return q with q[p[i]]==i for every index. Preserve p. The empty permutation has empty inverse.',
 buggy='def inverse(p):\n    return sorted(p)\n',
 gold='def inverse(p):\n    q=[0]*len(p)\n    for i,v in enumerate(p):\n        q[v]=i\n    return q\n',
 mutant='def inverse(p):\n    return list(p)\n',
 tests='for p in [[],[0],[1,0],[1,2,0],[2,0,3,1]]:\n    before=list(p)\n    q=solution.inverse(p)\n    assert len(q)==len(p) and p==before\n    assert all(q[p[i]]==i and p[q[i]]==i for i in range(len(p)))\n    assert solution.inverse(q)==p\n'),
 'mcp-progress-token-routing': dict(domain='mcp',cluster='local-progress-token-exact-type-routing',
 task='Repair route(expected,notice). expected is a string or exact integer progress token. notice is a dict with token and progress. Return progress only if token equals expected AND has the same exact type. Otherwise return None. A missing token never matches. Preserve notice. This is a local progress router, not a complete MCP validator.',
 buggy='def route(expected,notice):\n    return notice.get("progress")\n',
 gold='def route(expected,notice):\n    token=notice.get("token")\n    return notice.get("progress") if type(token) is type(expected) and token==expected else None\n',
 mutant='def route(expected,notice):\n    return notice.get("progress") if notice.get("token")==expected else None\n',
 tests='for e,n,w in [(1,{"token":1,"progress":0},0),(1,{"token":True,"progress":2},None),(0,{"token":False,"progress":3},None),("1",{"token":1,"progress":4},None),("x",{"token":"x","progress":5},5),(0,{"progress":6},None)]:\n    before=dict(n)\n    assert solution.route(e,n)==w and n==before\n')
}

def main():
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round213_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            path=folder/filename
            if path.exists():
                assert path.read_text()==content
            else:
                path.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    out=ROOT/'outputs/round213_scenario_validation.json'
    out.write_text(json.dumps(dict(new_scenes=4,development_authored=54,model_generations=0,independent_review=0,traces=traces),indent=2)+'\n')
    print(json.dumps(dict(scenes=4,isolated_executions=len(traces),passed=True)))

if __name__=='__main__':main()
