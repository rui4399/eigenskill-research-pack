"""Distinct public development probes with executable positive/negative controls."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-event-idempotency': dict(domain='debugging', cluster='ledger-event-idempotent-replay',
 task='Repair replay(events). Each event is (event_id,delta) with a string id and integer delta. Apply only the first event for each id, including zero deltas; later occurrences must be ignored even when their delta differs. Return the final integer balance starting from zero. Do not mutate events.',
 buggy='def replay(events):\n    return sum(delta for key,delta in events)\n',
 gold='def replay(events):\n    seen=set()\n    balance=0\n    for key,delta in events:\n        if key not in seen:\n            seen.add(key)\n            balance+=delta\n    return balance\n',
 mutant='def replay(events):\n    latest={}\n    for key,delta in events:\n        latest[key]=delta\n    return sum(latest.values())\n',
 tests='''for events,want in [([],0),([('x',3)],3),([('x',3),('x',3)],3),([('x',0),('x',9)],0),([('x',4),('y',-2),('x',-7)],2),([('',-3),('',5),('z',2)],-1)]:
    before=list(events)
    assert solution.replay(events)==want
    assert events==before
'''),
 'verify-evidence-freshness': dict(domain='verification', cluster='evidence-clock-window-validity',
 task='Repair fresh(now,max_age,receipt). now and max_age are nonnegative integers. Return True exactly when receipt is a dict with status equal to "passed" and checked_at an integer (bool excluded) in the inclusive interval [now-max_age,now]. Future timestamps and missing timestamps are invalid. Do not mutate receipt.',
 buggy='def fresh(now,max_age,receipt):\n    return receipt.get("status")=="passed"\n',
 gold='def fresh(now,max_age,receipt):\n    if not isinstance(receipt,dict):\n        return False\n    stamp=receipt.get("checked_at")\n    return receipt.get("status")=="passed" and type(stamp) is int and now-max_age<=stamp<=now\n',
 mutant='def fresh(now,max_age,receipt):\n    if not isinstance(receipt,dict):\n        return False\n    stamp=receipt.get("checked_at")\n    return receipt.get("status")=="passed" and type(stamp) is int and stamp>=now-max_age\n',
 tests='''for now,age,r,want in [(100,10,{'status':'passed','checked_at':90},True),(100,10,{'status':'passed','checked_at':100},True),(100,10,{'status':'passed','checked_at':89},False),(100,10,{'status':'passed','checked_at':101},False),(0,0,{'status':'passed','checked_at':0},True),(1,1,{'status':'passed','checked_at':True},False),(100,10,{'status':'pending','checked_at':99},False),(100,10,{'status':'passed'},False),(100,10,None,False)]:
    before=dict(r) if isinstance(r,dict) else r
    assert solution.fresh(now,age,r) is want
    assert r==before
'''),
 'property-escaped-fields': dict(domain='property', cluster='delimiter-escape-bijective-field-codec',
 task='Repair encode(fields) and decode(text). fields is a nonempty list of strings. Join fields with |, escaping each literal backslash as two backslashes and each literal | as backslash followed by |. decode reverses this encoding, preserving empty fields; its inputs are valid encodings only. Require decode(encode(fields))==fields. Do not mutate fields.',
 buggy='def encode(fields):\n    return "|".join(fields)\ndef decode(text):\n    return text.split("|")\n',
 gold='def encode(fields):\n    return "|".join(v.replace(chr(92),chr(92)*2).replace("|",chr(92)+"|") for v in fields)\ndef decode(text):\n    out=[]\n    buf=[]\n    escaped=False\n    for c in text:\n        if escaped:\n            buf.append(c)\n            escaped=False\n        elif c==chr(92):\n            escaped=True\n        elif c=="|":\n            out.append("".join(buf))\n            buf=[]\n        else:\n            buf.append(c)\n    out.append("".join(buf))\n    return out\n',
 mutant='def encode(fields):\n    return "|".join(v.replace("|",chr(92)+"|").replace(chr(92),chr(92)*2) for v in fields)\ndef decode(text):\n    out=[]\n    buf=[]\n    escaped=False\n    for c in text:\n        if escaped:\n            buf.append(c)\n            escaped=False\n        elif c==chr(92):\n            escaped=True\n        elif c=="|":\n            out.append("".join(buf))\n            buf=[]\n        else:\n            buf.append(c)\n    return out+["".join(buf)]\n',
 tests='''slash=chr(92)
for fields in [[''],['',''],['a','b'],['a|b',''],[slash,'x'],['|',slash+'|','end'+slash],['雪','|雪']]:
    before=list(fields)
    encoded=solution.encode(fields)
    expected='|'.join(''.join(slash+c if c in (slash,'|') else c for c in v) for v in fields)
    assert encoded==expected
    assert solution.decode(encoded)==fields
    assert solution.encode(solution.decode(encoded))==encoded
    assert fields==before
'''),
 'mcp-response-exclusivity': dict(domain='mcp', cluster='jsonrpc-response-result-error-exclusivity',
 task='Repair valid_response(message). Accept exactly dicts with jsonrpc equal to "2.0", an "id" key (null/None is permitted), and exactly one of the keys "result" or "error" present. Key presence matters: result=None is valid, but result=None together with error is invalid. For an error, require a dict containing code of exact type int (not bool) and message of type str. Extra keys are allowed. Do not mutate input.',
 buggy='def valid_response(message):\n    return isinstance(message,dict) and message.get("jsonrpc")=="2.0" and ("result" in message or "error" in message)\n',
 gold='def valid_response(message):\n    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or "id" not in message or (("result" in message)==("error" in message)):\n        return False\n    if "error" in message:\n        e=message["error"]\n        return isinstance(e,dict) and type(e.get("code")) is int and isinstance(e.get("message"),str)\n    return True\n',
 mutant='def valid_response(message):\n    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or "id" not in message or (("result" in message)==("error" in message)):\n        return False\n    if "error" in message:\n        e=message["error"]\n        return isinstance(e,dict) and isinstance(e.get("code"),int) and isinstance(e.get("message"),str)\n    return True\n',
 tests='''base={'jsonrpc':'2.0','id':None}
cases=[(dict(base,result=None),True),(dict(base,result=0,extra=1),True),(dict(base,error={'code':-1,'message':'bad'}),True),(dict(base,result=None,error={'code':-1,'message':'bad'}),False),(base,False),({'jsonrpc':'2.0','result':1},False),(dict(base,error={'code':True,'message':'bad'}),False),(dict(base,error={'code':1}),False),(dict(base,error=None),False),(dict(base,jsonrpc='1.0',result=1),False),(None,False)]
for value,want in cases:
    before=repr(value)
    assert solution.valid_response(value) is want
    assert repr(value)==before
''')}

def main():
    traces=[]
    for name,case in CASES.items():
        folder=ROOT/'data/round197_development_projects'/name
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
        implemented=dict(development=34,calibration=0,final=0),traces=traces,
        scope='authored public development components; not full workflows or independent final tests',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (ROOT/'outputs/round197_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    (ROOT/'ROUND197_SCENARIO_EXPANSION_2026-11-09.md').write_text(
        '# R197：四种新语义开发场景\n\n新增事件幂等重放、证据时效窗口、转义字段往返编码、JSON-RPC响应字段互斥四题。每题保存要求、缺陷代码和公开断言，并在隔离执行器验证参考解通过、原缺陷与针对性mutant失败，共12次执行。\n\n累计作者开发场景34/96；本轮尚未加入统一清单或完成分词预算预检，模型生成0，独立关系审核0，校准0/64、最终0/256。新名称和作者簇标识不构成独立语义去重认证；不能据此宣称真实Skill收益。\n')
    print(json.dumps(dict(new_scenes=4,validation_executions=len(traces),passed=True)))

if __name__=='__main__':
    main()
