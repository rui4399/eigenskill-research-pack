"""Four new authored development contracts; no live experiment mutation."""
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-prefix-quota': dict(domain='debugging',cluster='ordered-prefix-admission-stop-on-overflow',
 task='Repair admitted(costs,budget). Costs and budget are nonnegative integers. Admit the longest initial prefix whose cumulative cost is at most budget; stop at the first overflow, even if later costs fit. Return the number admitted. Preserve costs.',
 buggy='def admitted(costs,budget):\n    return sum(c<=budget for c in costs)\n',
 gold='def admitted(costs,budget):\n    total=0\n    for i,c in enumerate(costs):\n        if total+c>budget:\n            return i\n        total+=c\n    return len(costs)\n',
 mutant='def admitted(costs,budget):\n    total=0\n    for i,c in enumerate(costs):\n        if total+c>=budget:\n            return i\n        total+=c\n    return len(costs)\n',
 tests='for xs,b,w in [([],0,0),([0,0],0,2),([2,3,0],5,3),([6,1],5,0),([2,4,1],5,1),([1,2,3],5,2)]:\n    before=list(xs)\n    assert solution.admitted(xs,b)==w and xs==before\n'),
 'verify-independent-witnesses': dict(domain='verification',cluster='distinct-witness-quorum-with-negative-veto',
 task='Repair approved(revision,quorum,records). quorum is a positive integer; records are (revision,witness,status) tuples. Only target revision records count. Any target status other than "pass" vetoes approval. Otherwise at least quorum distinct witness names must have passed. Repeated passes by one witness count once. Return bool.',
 buggy='def approved(revision,quorum,records):\n    return sum(r==revision and s=="pass" for r,w,s in records)>=quorum\n',
 gold='def approved(revision,quorum,records):\n    rows=[(w,s) for r,w,s in records if r==revision]\n    return all(s=="pass" for w,s in rows) and len({w for w,s in rows})>=quorum\n',
 mutant='def approved(revision,quorum,records):\n    return len({w for r,w,s in records if r==revision and s=="pass"})>=quorum\n',
 tests='for q,rs,w in [(1,[],False),(1,[("r","a","pass")],True),(2,[("r","a","pass")]*2,False),(2,[("r","a","pass"),("r","b","pass")],True),(1,[("r","a","pass"),("r","b","fail")],False),(1,[("x","b","fail"),("r","a","pass")],True)]:\n    assert solution.approved("r",q,rs) is w\n'),
 'property-rle-roundtrip': dict(domain='property',cluster='consecutive-run-encoding-not-global-frequency',
 task='Repair runs(values), a run-length encoder for a list of integers. Return list of (value,count) tuples for maximal consecutive equal runs in original order. Equal values separated by other values must remain separate. Empty gives []. Do not mutate input.',
 buggy='def runs(values):\n    return [(x,values.count(x)) for x in dict.fromkeys(values)]\n',
 gold='def runs(values):\n    out=[]\n    for x in values:\n        if out and out[-1][0]==x:\n            out[-1]=(x,out[-1][1]+1)\n        else:\n            out.append((x,1))\n    return out\n',
 mutant='def runs(values):\n    out=[]\n    for x in values:\n        if out and out[-1][0]==x:\n            out[-1]=(x,out[-1][1]+1)\n        else:\n            out.append((x,0))\n    return out\n',
 tests='for xs,w in [([],[]),([1],[(1,1)]),([1,1,2,1],[(1,2),(2,1),(1,1)]),([0,0,-1,-1],[(0,2),(-1,2)])]:\n    before=list(xs)\n    out=solution.runs(xs)\n    assert out==w and xs==before\n    assert [v for v,n in out for _ in range(n)]==xs\n    assert all(n>0 for v,n in out)\n'),
 'mcp-request-id-validation': dict(domain='mcp',cluster='local-jsonrpc-id-type-bool-exclusion',
 task='Repair request_id(message). This local JSON-RPC consumer requires a dict with jsonrpc exactly "2.0" and method a nonempty string. If id is absent return (False,None), indicating notification. If present, id must be a string or integer but never bool or None; return (True,id). Otherwise raise ValueError. Additional fields are allowed. This is a local contract, not a complete MCP protocol validator.',
 buggy='def request_id(message):\n    return (True,message["id"]) if message.get("id") else (False,None)\n',
 gold='def request_id(message):\n    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or not isinstance(message.get("method"),str) or not message["method"]:\n        raise ValueError("envelope")\n    if "id" not in message:\n        return (False,None)\n    v=message["id"]\n    if type(v) not in (str,int):\n        raise ValueError("id")\n    return (True,v)\n',
 mutant='def request_id(message):\n    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or not isinstance(message.get("method"),str) or not message["method"]:\n        raise ValueError("envelope")\n    if "id" not in message:\n        return (False,None)\n    v=message["id"]\n    if not isinstance(v,(str,int)):\n        raise ValueError("id")\n    return (True,v)\n',
 tests='base={"jsonrpc":"2.0","method":"tools/list"}\nassert solution.request_id(base)==(False,None)\nfor v in [0,-1,"","abc"]:\n    assert solution.request_id(dict(base,id=v))==(True,v)\nfor x in [None,{},dict(base,method=""),dict(base,jsonrpc="1.0"),dict(base,id=True),dict(base,id=False),dict(base,id=None),dict(base,id=1.5)]:\n    try:\n        solution.request_id(x)\n    except ValueError:\n        pass\n    else:\n        assert False,"invalid request accepted"\n')
}

def main():
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round210_development_projects'/name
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
    (ROOT/'outputs/round210_scenario_validation.json').write_text(json.dumps(dict(new_scenes=4,development_authored=50,model_generations=0,independent_review=0,traces=traces),indent=2)+'\n')
    print(json.dumps(dict(scenes=4,isolated_executions=len(traces),passed=True)))

if __name__=='__main__':
    main()
