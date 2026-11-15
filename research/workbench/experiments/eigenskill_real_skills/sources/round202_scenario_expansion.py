"""Four new authored development contracts; frozen existing runs unaffected."""
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-linear-retry-backoff': dict(domain='debugging',cluster='retry-exponential-cap-before-jitter',
 task='Repair retry_delay(attempt,base,cap,jitter). attempt is a nonnegative integer and base, cap, jitter are nonnegative numbers. Compute min(cap, base * 2**attempt) + jitter. The cap applies before adding jitter. No rounding.',
 buggy='def retry_delay(attempt,base,cap,jitter):\n    return min(cap,base*attempt+jitter)\n',
 gold='def retry_delay(attempt,base,cap,jitter):\n    return min(cap,base*2**attempt)+jitter\n',
 mutant='def retry_delay(attempt,base,cap,jitter):\n    return min(cap,base*2**attempt+jitter)\n',
 tests='for a,b,c,j,w in [(0,2,20,0,2),(3,2,20,0,16),(5,2,20,3,23),(0,8,4,2,6),(2,0,10,1,1),(2,0.5,10,0.25,2.25)]:\n    assert solution.retry_delay(a,b,c,j)==w\n'),
 'verify-artifact-quorum': dict(domain='verification',cluster='distinct-signer-artifact-quorum',
 task='Repair approved(digest,required,receipts). required is a positive integer. Each receipt is (signer,artifact_digest,status). Count distinct signers with an approved receipt for the requested digest. A rejected receipt for that digest disqualifies that signer even if they also approved; pending does not disqualify. Other digests are ignored. Return whether at least required eligible distinct signers remain.',
 buggy='def approved(digest,required,receipts):\n    return sum(d==digest and s=="approved" for who,d,s in receipts)>=required\n',
 gold='def approved(digest,required,receipts):\n    good={who for who,d,s in receipts if d==digest and s=="approved"}\n    bad={who for who,d,s in receipts if d==digest and s=="rejected"}\n    return len(good-bad)>=required\n',
 mutant='def approved(digest,required,receipts):\n    return len({who for who,d,s in receipts if d==digest and s=="approved"})>=required\n',
 tests='for n,r,w in [(1,[],False),(1,[("a","x","approved")],True),(2,[("a","x","approved")]*2,False),(1,[("a","x","approved"),("a","x","rejected")],False),(1,[("a","x","approved"),("a","y","rejected")],True),(1,[("a","x","approved"),("a","x","pending")],True),(2,[("a","x","approved"),("b","x","approved")],True)]:\n    assert solution.approved("x",n,r) is w\n'),
 'property-coordinate-rotation': dict(domain='property',cluster='quarter-turn-coordinate-group-action',
 task='Repair rotate(point,k). point is an integer (x,y) tuple. Return the point after k counterclockwise quarter turns around the origin, for any integer k including negative values. A single turn maps (x,y) to (-y,x). Four turns are the identity. Return a tuple.',
 buggy='def rotate(point,k):\n    x,y=point\n    return (-y,x) if k else point\n',
 gold='def rotate(point,k):\n    x,y=point\n    for _ in range(k%4):\n        x,y=-y,x\n    return (x,y)\n',
 mutant='def rotate(point,k):\n    x,y=point\n    for _ in range(abs(k)%4):\n        x,y=-y,x\n    return (x,y)\n',
 tests='for p in [(2,3),(0,0),(-4,1)]:\n    for k in range(-9,10):\n        want=[p,(-p[1],p[0]),(-p[0],-p[1]),(p[1],-p[0])][k%4]\n        assert solution.rotate(p,k)==want\n        assert type(solution.rotate(p,k)) is tuple\n        assert solution.rotate(solution.rotate(p,k),-k)==p\n'),
 'mcp-tool-schema-required': dict(domain='mcp',cluster='tool-object-schema-required-key-validation',
 task='Repair valid_schema(schema). Accept a dict with type="object", properties a dict mapping string names to dict schemas, and optional required a list of distinct strings each present in properties. Omitted required means an empty list. Reject duplicate required names, absent names, non-string property names and non-dict property schemas. Additional keys are allowed. Do not mutate input.',
 buggy='def valid_schema(schema):\n    return isinstance(schema,dict) and schema.get("type")=="object"\n',
 gold='def valid_schema(schema):\n    if not isinstance(schema,dict) or schema.get("type")!="object":\n        return False\n    p=schema.get("properties")\n    r=schema.get("required",[])\n    return isinstance(p,dict) and all(isinstance(k,str) and isinstance(v,dict) for k,v in p.items()) and isinstance(r,list) and all(isinstance(k,str) and k in p for k in r) and len(set(r))==len(r)\n',
 mutant='def valid_schema(schema):\n    if not isinstance(schema,dict) or schema.get("type")!="object":\n        return False\n    p=schema.get("properties")\n    r=schema.get("required",[])\n    return isinstance(p,dict) and all(isinstance(k,str) and isinstance(v,dict) for k,v in p.items()) and isinstance(r,list) and all(isinstance(k,str) and k in p for k in r)\n',
 tests='for s,w in [({"type":"object","properties":{}},True),({"type":"object","properties":{"x":{}},"required":["x"]},True),({"type":"object","properties":{"x":{}},"required":["x","x"]},False),({"type":"object","properties":{},"required":["x"]},False),({"type":"object","properties":{1:{}}},False),({"type":"object","properties":{"x":1}},False),({"type":"object","properties":{},"required":"x"},False),({"type":"object"},False),(None,False)]:\n    before=repr(s)\n    assert solution.valid_schema(s) is w\n    assert repr(s)==before\n')
}

def main():
    traces=[]
    for name,case in CASES.items():
        folder=ROOT/'data/round202_development_projects'/name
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
        implemented=dict(development=42,calibration=0,final=0),traces=traces)
    (ROOT/'outputs/round202_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    (ROOT/'ROUND202_SCENARIO_EXPANSION_2026-11-09.md').write_text(
        '# R202：新增四个开发场景\n\n退避上限与抖动顺序、指定产物的独立签署者法定人数、坐标旋转群作用、工具输入Schema必填字段四个作者场景。参考解通过，原缺陷和针对性mutant失败，共12次隔离执行。\n\n累计作者开发场景42/96，校准0/64，最终0/256。新四题尚未加入统一输入清单，未完成独立语义去重、关系审核或模型生成，不能作为Skill收益证据。R191冻结输入、评分和原进程保持不变。\n',encoding='utf-8')
    print(json.dumps(dict(new_scenes=4,validation_executions=len(traces),passed=True)))

if __name__=='__main__':
    main()
