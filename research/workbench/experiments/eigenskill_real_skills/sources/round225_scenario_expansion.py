"""New public development contracts; no inference or frozen protocol edits."""
import hashlib
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-numeric-version': dict(domain='debugging', cluster='numeric-version-segment-order',
 task='Repair compare(a,b). Versions are nonempty strings of nonnegative decimal integer segments separated by dots. Leading zeros are allowed. Compare segments numerically, padding missing trailing segments with zero. Return -1,0,1. No prerelease syntax is used.',
 buggy='def compare(a,b):\n    return (a>b)-(a<b)\n',
 gold='def compare(a,b):\n    x=[int(t) for t in a.split(".")]; y=[int(t) for t in b.split(".")]\n    n=max(len(x),len(y)); x += [0]*(n-len(x)); y += [0]*(n-len(y))\n    return (x>y)-(x<y)\n',
 mutant='def compare(a,b):\n    x=[int(t) for t in a.split(".")]; y=[int(t) for t in b.split(".")]\n    return (x>y)-(x<y)\n',
 tests='for a,b,w in [("1.10","1.2",1),("1","1.0.0",0),("01.002","1.2",0),("0.9","1",-1),("2.0.1","2",1),("0","0.0",0)]:\n    assert solution.compare(a,b)==w\n    assert solution.compare(b,a)==-w\n'),
 'verify-critical-path': dict(domain='verification', cluster='dependency-critical-path-deadline',
 task='Repair meets_deadline(durations,deps,deadline). durations maps job names to nonnegative integer durations. deps maps each job to prerequisite names. Inputs form a DAG, every job and prerequisite exists. Jobs run in unlimited parallelism after all prerequisites finish; all start times are nonnegative. Accept iff earliest finish of all jobs is <= deadline. Empty jobs finish at time zero. Preserve inputs.',
 buggy='def meets_deadline(durations,deps,deadline):\n    return sum(durations.values())<=deadline\n',
 gold='def meets_deadline(durations,deps,deadline):\n    done={}\n    def finish(job):\n        if job not in done:done[job]=durations[job]+max((finish(p) for p in deps[job]),default=0)\n        return done[job]\n    return max((finish(j) for j in durations),default=0)<=deadline\n',
 mutant='def meets_deadline(durations,deps,deadline):\n    return max(durations.values(),default=0)<=deadline\n',
 tests='for d,p,t,w in [({}, {},0,True),({}, {},-1,False),({"a":3,"b":4},{"a":[],"b":[]},4,True),({"a":3,"b":4},{"a":[],"b":["a"]},4,False),({"a":3,"b":4,"c":2},{"a":[],"b":[],"c":["a","b"]},6,True),({"a":3,"b":4,"c":2},{"a":[],"b":[],"c":["a","b"]},5,False)]:\n    saved=dict(d); old={k:list(v) for k,v in p.items()}\n    assert solution.meets_deadline(d,p,t)==w and d==saved and p==old\n'),
 'property-renaming-pattern': dict(domain='property', cluster='bijective-symbol-renaming-pattern-oracle',
 task='Repair same_pattern(a,b), an oracle for symbol-renaming invariance. Inputs are lists of string symbols. Return True iff some bijection between used symbols maps a positionwise to b. Repeated symbols must map consistently and different symbols must stay different. Empty lists match. Preserve inputs.',
 buggy='def same_pattern(a,b):\n    return len(a)==len(b) and len(set(a))==len(set(b))\n',
 gold='def same_pattern(a,b):\n    if len(a)!=len(b):return False\n    forward={}; backward={}\n    for x,y in zip(a,b):\n        if x in forward and forward[x]!=y:return False\n        if y in backward and backward[y]!=x:return False\n        forward[x]=y; backward[y]=x\n    return True\n',
 mutant='def same_pattern(a,b):\n    if len(a)!=len(b):return False\n    forward={}\n    for x,y in zip(a,b):\n        if x in forward and forward[x]!=y:return False\n        forward[x]=y\n    return True\n',
 tests='for a,b,w in [([],[],True),(["a"],[],False),(["a","b","a"],["x","y","x"],True),(["a","b","a"],["x","x","y"],False),(["a","b"],["x","x"],False),(["a","a"],["x","y"],False),(["a","b","c","a"],["q","r","s","q"],True)]:\n    x=list(a); y=list(b)\n    assert solution.same_pattern(a,b)==w and a==x and b==y\n'),
 'mcp-batch-response-filter': dict(domain='mcp', cluster='local-batch-response-id-order-filter',
 task='Repair responses(batch). This local JSON-RPC adapter receives a list of already validated request dicts, each with method and optional id. Return one dict {"jsonrpc":"2.0","id":id,"result":method} for every item having an id key, in arrival order. Notifications have no id key and yield no response. An explicit id of 0, empty string, or None still requires a response under this local adapter contract. Empty input yields an empty list. Preserve input dicts. This is a local adapter contract, not a claim that every JSON-RPC endpoint accepts all these IDs.',
 buggy='def responses(batch):\n    return [{"jsonrpc":"2.0","id":x.get("id"),"result":x["method"]} for x in batch]\n',
 gold='def responses(batch):\n    return [{"jsonrpc":"2.0","id":x["id"],"result":x["method"]} for x in batch if "id" in x]\n',
 mutant='def responses(batch):\n    return [{"jsonrpc":"2.0","id":x["id"],"result":x["method"]} for x in batch if x.get("id")]\n',
 tests='for batch in [[],[{"method":"note"}],[{"method":"a","id":0},{"method":"note"},{"method":"b","id":""},{"method":"c","id":None},{"method":"d","id":7}]]:\n    before=[dict(x) for x in batch]\n    want=[{"jsonrpc":"2.0","id":x["id"],"result":x["method"]} for x in batch if "id" in x]\n    assert solution.responses(batch)==want and batch==before\n')
}

def main():
    manifest=json.loads((ROOT/'data/round221_development_manifest.json').read_text())
    assert not set(CASES)&{t['task'] for t in manifest['tasks']}
    out=ROOT/'outputs/round225_scenario_validation.json'
    assert not out.exists(), 'Refuse overwrite'
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round225_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            p=folder/filename
            if p.exists(): assert p.read_text()==content
            else:p.write_text(content)
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(authored_tasks=66,integrated_tasks=62,model_generations=0,
        independent_reviews=0,traces=traces,
        source_sha256=hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest(),
        overlap_notes={
        'debug-numeric-version':'Review overlap with lexicographic and sorting predicates; new ID does not establish independence.',
        'verify-critical-path':'Dependency-cycle task shares DAG concepts; conservatively review and bind before splitting.',
        'property-renaming-pattern':'Compare permutation and conservation oracles; a bijection contract is not independent by declaration.',
        'mcp-batch-response-filter':'Directly related to notification-dispatch and request-ID tasks; provisionally same-family, not an additional independent scene.'})
    out.write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(dict(authored_tasks=66,integrated_tasks=62,executions=12,gold_passed=4,negative_failed=8,model_generations=0)))

if __name__=='__main__':main()
