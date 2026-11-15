"""New public development candidates, separate from the live R250 manifest."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-simultaneous-diffusion': dict(domain='debugging', cluster='synchronous-neighbor-state-update',
  task='Repair diffuse(values). values is a list of integers representing a line, not a ring. Return a NEW list where position i is the sum of its existing immediate neighbors in the ORIGINAL list (i-1 and i+1). Missing neighbors contribute zero. Do not include values[i], update sequentially, or mutate values. Empty input returns [].',
  buggy='def diffuse(values):\n    for i in range(len(values)):\n        values[i]=(values[i-1] if i else 0)+(values[i+1] if i+1<len(values) else 0)\n    return values\n',
  gold='def diffuse(values):\n    return [(values[i-1] if i else 0)+(values[i+1] if i+1<len(values) else 0) for i in range(len(values))]\n',
  mutant='def diffuse(values):\n    return [values[i-1]+values[(i+1)%len(values)] for i in range(len(values))]\n',
  tests='from itertools import product\nfor n in range(6):\n    for seq in product([-2,0,3],repeat=n):\n        values=list(seq); saved=list(values)\n        expected=[sum(v for j,v in enumerate(saved) if abs(j-i)==1) for i in range(n)]\n        result=solution.diffuse(values)\n        assert result==expected and result is not values and values==saved\n'),
 'verify-rounded-display-evidence': dict(domain='verification', cluster='rounded-measurement-universal-threshold-certification',
  task='Repair certified(reading,limit). reading and limit are integer measurement units. A displayed reading r represents an unknown TRUE value in the half-open interval [r-1,r+1). Return True iff EVERY compatible true value is <=limit. Decide from the full uncertainty interval, not just its midpoint. Negative readings and limits are allowed.',
  buggy='def certified(reading,limit):\n    return reading<=limit\n',
  gold='def certified(reading,limit):\n    return reading+1<=limit\n',
  mutant='def certified(reading,limit):\n    return reading+1<limit\n',
  tests='for r in range(-5,6):\n    for limit in range(-6,7):\n        samples=[r-1+k/8 for k in range(16)]\n        expected=all(x<=limit for x in samples)\n        assert solution.certified(r,limit) is expected\n'),
 'property-discrete-convolution': dict(domain='property', cluster='finite-sequence-convolution-coefficient-oracle',
  task='Repair valid_convolution(a,b,c). a,b,c are lists of integers. Return True iff c is the exact discrete convolution of a and b: c[k]=sum(a[i]*b[j] for all valid i,j with i+j=k), and len(c)=len(a)+len(b)-1. If EITHER input is empty, the only valid c is []. Preserve all three inputs. Total-sum equality alone is insufficient.',
  buggy='def valid_convolution(a,b,c):\n    return sum(c)==sum(a)*sum(b)\n',
  gold='def valid_convolution(a,b,c):\n    expected=[0]*(len(a)+len(b)-1) if a and b else []\n    for i,x in enumerate(a):\n        for j,y in enumerate(b):\n            expected[i+j]+=x*y\n    return c==expected\n',
  mutant='def valid_convolution(a,b,c):\n    expected=[0]*(len(a)+len(b)-1) if a and b else []\n    for i,x in enumerate(a):\n        for j,y in enumerate(b):\n            expected[i+j]+=x*y\n    return c==list(reversed(expected))\n',
  tests='from itertools import product\nseqs=[list(s) for n in range(3) for s in product([-1,0,2],repeat=n)]\nfor a in seqs:\n    for b in seqs:\n        expected=[sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)) for k in range(len(a)+len(b)-1)] if a and b else []\n        candidates=[expected,expected+[0],list(reversed(expected)),[],[0]*len(expected)]\n        if expected:\n            bad=list(expected); bad[0]+=1; bad[-1]-=1; candidates.append(bad)\n        for c in candidates:\n            saved=(list(a),list(b),list(c))\n            assert solution.valid_convolution(a,b,c) is (c==expected)\n            assert (a,b,c)==saved\n'),
 'mcp-local-argument-presence': dict(domain='mcp', cluster='adapter-missing-null-falsy-argument-distinction',
  task='Repair resolve(arguments,key,default,nullable). This LOCAL tool adapter receives a dictionary, a string key, any default value, and a boolean nullable. If key is ABSENT return (True,default). If present with None, return (True,None) when nullable, otherwise (False,None). Every other present value, including False, 0, empty string/list/dict, returns (True,value). Preserve arguments. This local policy is not an MCP protocol conformance test.',
  buggy='def resolve(arguments,key,default,nullable):\n    value=arguments.get(key) or default\n    return (True,value)\n',
  gold='def resolve(arguments,key,default,nullable):\n    if key not in arguments: return (True,default)\n    value=arguments[key]\n    if value is None and not nullable: return (False,None)\n    return (True,value)\n',
  mutant='def resolve(arguments,key,default,nullable):\n    value=arguments.get(key)\n    if value is None: return (True,default)\n    return (True,value)\n',
  tests='import json\nfor present in [False,True]:\n    for value in [None,False,0,"",[],{},3,"ok"]:\n        for default in [None,9,"fallback"]:\n            for nullable in [False,True]:\n                args={"other":7}\n                if present: args["x"]=value\n                saved=json.dumps(args,sort_keys=True)\n                expected=(True,default) if not present else ((nullable,None) if value is None else (True,value))\n                result=solution.resolve(args,"x",default,nullable)\n                assert result==expected\n                assert type(result[0]) is bool\n                assert json.dumps(args,sort_keys=True)==saved\n'),
}

def main():
    frozen=ROOT/'data/round250_development_acceptance_v2.json'
    before=hashlib.sha256(frozen.read_bytes()).hexdigest()
    existing=json.loads(frozen.read_text())
    assert not set(CASES)&{t['task'] for t in existing['tasks']}
    target=ROOT/'outputs/round253_candidate_validation.json'
    assert not target.exists()
    traces=[]
    for name,c in CASES.items():
        for variant in ('gold','buggy','mutant'):
            execution=grade(c,c[variant])
            assert (execution['exit_code']==0)==(variant=='gold'),(name,variant,execution)
            traces.append(dict(task=name,variant=variant,execution=execution))
    assert hashlib.sha256(frozen.read_bytes()).hexdigest()==before
    payload=dict(authored_tasks=82,live_integrated_tasks=78,model_generations=0,
                 frozen_manifest_sha256=before,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 independent_review=False,traces=traces,
                 overlap_limits=['Diffusion overlaps ordered state update and snapshot families.',
                  'Uncertainty evidence overlaps tolerance and threshold verification.',
                  'Convolution overlaps polynomial and algebraic oracle families.',
                  'Argument presence overlaps existing validation and cursor-presence families.'])
    target.write_text(json.dumps(payload,indent=2)+'\n')
    folder=ROOT/'data/round253_development_candidates'
    folder.mkdir(exist_ok=True)
    for name,c in CASES.items():
        child=folder/name;child.mkdir(exist_ok=False)
        (child/'TASK.md').write_text(c['task']+'\n')
        (child/'solution.py').write_text(c['buggy'])
        (child/'tests.py').write_text(test_source(c))
    (ROOT/'ROUND253_DEVELOPMENT_CANDIDATES_2026-11-09.md').write_text(
      '# R253：四项公开开发候选任务\n\n实际执行12次冻结评分器调用：4参考通过，8缺陷/定向变异拒绝。无模型生成。\n\n'
      +'\n'.join('- '+name+'：'+c['cluster'] for name,c in CASES.items())
      +'\n\n作者任务数82；正在运行的R250清单保持78题且SHA不变。新增题未整合、未完成五模型输入预检、未独立审核。不能称为82独立场景。\n\n'
      +'\n'.join('- '+s for s in payload['overlap_limits'])
      +'\n\n所有测试仅覆盖有限输入；12次执行不是模型行为结果。校准与最终测试未动。\n')
    print(json.dumps(dict(executions=len(traces),gold_passed=4,negative_rejected=8,authored_tasks=82,live_tasks=78,model_generations=0)))

if __name__=='__main__':main()
