"""Four public development contracts; no model generation or relation claims."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-history-snapshot': dict(domain='debugging', cluster='nested-mutable-history-aliasing',
 task='Repair remember(history,current). current maps strings to lists of integers. Append an independent snapshot of current to history in place and return None. Later mutation of current, its lists, or the snapshot must not affect the other. Preserve existing history entries and preserve current.',
 buggy='def remember(history,current):\n    history.append(current)\n',
 gold='def remember(history,current):\n    history.append({k:list(v) for k,v in current.items()})\n',
 mutant='def remember(history,current):\n    history.append(dict(current))\n',
 tests='old={"old":[9]}; h=[old]; c={"a":[1],"b":[]}\nassert solution.remember(h,c) is None\nassert len(h)==2 and h[0] is old and c=={"a":[1],"b":[]}\nc["a"].append(2); c["b"].append(3); c["new"]=[]\nassert h[1]=={"a":[1],"b":[]}\nh[1]["a"].append(7)\nassert c["a"]==[1,2]\nassert solution.remember(h,{}) is None and h[-1]=={}\n'),
 'verify-evidence-consistency': dict(domain='verification', cluster='scoped-observation-contradiction-veto',
 task='Repair verdict(target,records). Each record is (subject,status), status pass or fail. Return "unsupported" if no record matches target, "pass" if all matching records pass, "fail" if all fail, and "conflict" if both occur. Ignore other subjects. Record order must not change the result. Preserve records. This local contract reports contradictions rather than choosing the latest observation.',
 buggy='def verdict(target,records):\n    return next((s for t,s in records if t==target),"unsupported")\n',
 gold='def verdict(target,records):\n    seen={s for t,s in records if t==target}\n    if not seen:return "unsupported"\n    return next(iter(seen)) if len(seen)==1 else "conflict"\n',
 mutant='def verdict(target,records):\n    seen={s for t,s in records if t==target}\n    return "fail" if "fail" in seen else "pass" if seen else "unsupported"\n',
 tests='for rows,w in [([],"unsupported"),([("b","fail")],"unsupported"),([("a","pass"),("a","pass")],"pass"),([("a","fail")],"fail"),([("a","pass"),("a","fail"),("b","pass")],"conflict")]:\n    before=list(rows)\n    assert solution.verdict("a",rows)==w\n    assert solution.verdict("a",list(reversed(rows)))==w and rows==before\n'),
 'property-finite-difference': dict(domain='property', cluster='finite-difference-discrete-integration',
 task='Repair differences(xs) and restore(first,ds). For a nonempty integer list xs, differences returns consecutive signed changes xs[i+1]-xs[i]. restore returns the sequence starting at first and cumulatively adding ds. Require restore(xs[0],differences(xs))==xs. For a singleton the differences are empty. Preserve both input lists.',
 buggy='def differences(xs):\n    return [abs(b-a) for a,b in zip(xs,xs[1:])]\ndef restore(first,ds):\n    return [first]+[first+d for d in ds]\n',
 gold='def differences(xs):\n    return [b-a for a,b in zip(xs,xs[1:])]\ndef restore(first,ds):\n    out=[first]\n    for d in ds:out.append(out[-1]+d)\n    return out\n',
 mutant='def differences(xs):\n    return [b-a for a,b in zip(xs,xs[1:])]\ndef restore(first,ds):\n    return [first]+[first+d for d in ds]\n',
 tests='for xs in [[0],[1,4,2,-3],[-2,-2,5],[7,6,5,4]]:\n    before=list(xs); ds=solution.differences(xs); saved=list(ds)\n    assert ds==[xs[i+1]-xs[i] for i in range(len(xs)-1)]\n    assert solution.restore(xs[0],ds)==xs and xs==before and ds==saved\nassert solution.restore(3,[])==[3]\n'),
 'mcp-qualified-tool-routing': dict(domain='mcp', cluster='local-tool-namespace-collision-resolution',
 task='Repair resolve(catalog,server,name). catalog maps server names to lists of tool names. If server is not None, return (server,name) only when that server advertises name. If server is None, return the unique (server,name) advertising it, or None for absent or ambiguous names. Duplicate advertisements within one server count once. Preserve catalog. This is a local gateway routing contract, not a claim that MCP mandates qualified names.',
 buggy='def resolve(catalog,server,name):\n    return next(((s,name) for s,tools in catalog.items() if name in tools),None)\n',
 gold='def resolve(catalog,server,name):\n    if server is not None:return (server,name) if name in catalog.get(server,[]) else None\n    matches=[s for s,tools in catalog.items() if name in tools]\n    return (matches[0],name) if len(matches)==1 else None\n',
 mutant='def resolve(catalog,server,name):\n    if server:return (server,name) if name in catalog.get(server,[]) else None\n    matches=[s for s,tools in catalog.items() if name in tools]\n    return (matches[0],name) if len(matches)==1 else None\n',
 tests='c={"a":["find","find","only"],"b":["find"],"":["empty","find"]}; before={k:list(v) for k,v in c.items()}\nfor s,n,w in [(None,"find",None),(None,"only",("a","only")),(None,"absent",None),("b","find",("b","find")),("b","only",None),("missing","find",None),("","find",("","find")),("","empty",("","empty"))]:\n    assert solution.resolve(c,s,n)==w and c==before\n')
}

def main():
    previous=json.loads((ROOT/'data/round214_development_manifest.json').read_text())
    assert not ({c['task'] for c in previous['tasks']} & set(CASES))
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round217_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            path=folder/filename
            if path.exists():assert path.read_text()==content
            else:path.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(new_authored_scenes=4,development_authored=58,integrated_preflight_scenes=54,
        independent_review=0,model_generations=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),traces=traces,
        overlap_notes={'verify-evidence-consistency':'Compare prior latest/veto verification evidence families before declaring independence.',
        'property-finite-difference':'Compare prefix roundtrip and other invertible representation tasks; do not equate a new identifier with a new semantic family.'})
    (ROOT/'outputs/round217_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(dict(scenes=4,isolated_executions=len(traces),gold_passed=4,negative_controls_failed=8,model_generations=0)))

if __name__=='__main__':main()
