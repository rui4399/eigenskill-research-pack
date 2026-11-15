"""Four additional functional development scenes with explicit regression oracles."""
import hashlib,json
from pathlib import Path
from round171_real_projects import ROOT,test_source
from round179_project_repair import grade

CASES={
 'debug-atomic-transfer':dict(domain='debugging',cluster='ledger-transfer-atomicity',
 task='Repair transfer(balances,source,target,amount). balances maps account names to nonnegative integer balances; amount is an integer. Return False without mutation for missing accounts, amount<=0, or insufficient source funds. Otherwise transfer amount and return True. A transfer to the same account succeeds if funded but leaves its balance unchanged. Preserve the dict identity.',
 buggy='def transfer(balances,source,target,amount):\n    if source not in balances or target not in balances or amount<=0:\n        return False\n    balances[source]-=amount\n    if balances[source]<0:\n        return False\n    balances[target]+=amount\n    return True\n',
 gold='def transfer(balances,source,target,amount):\n    if source not in balances or target not in balances or amount<=0 or balances[source]<amount:\n        return False\n    balances[source]-=amount\n    balances[target]+=amount\n    return True\n',
 mutant='def transfer(balances,source,target,amount):\n    if source==target:\n        return True\n    if source not in balances or target not in balances or amount<=0 or balances[source]<amount:\n        return False\n    balances[source]-=amount\n    balances[target]+=amount\n    return True\n',
 tests='''for src,dst,amt in [('a','b',6),('a','z',1),('z','a',1),('a','b',0),('a','b',-1),('a','a',6),('z','z',1)]:
    b={'a':5,'b':2}; before=dict(b)
    assert solution.transfer(b,src,dst,amt) is False
    assert b==before
b={'a':5,'b':2}; alias=b
assert solution.transfer(b,'a','b',5) is True
assert b=={'a':0,'b':7} and b is alias
assert solution.transfer(b,'b','b',7) is True
assert b=={'a':0,'b':7}
'''),
 'verify-build-matrix':dict(domain='verification',cluster='required-platform-artifact-evidence',
 task='Repair complete(revision,required,receipts). required is a nonempty list of unique platform strings. Each receipt is a dict; only receipts with revision==revision and platform in required count. For each required platform use the last matching receipt in list order. Return True iff every required platform has such a receipt with status exactly "passed" and artifact a nonempty string. Empty required returns False. Do not mutate inputs.',
 buggy='def complete(revision,required,receipts):\n    return bool(required) and any(r.get("revision")==revision and r.get("status")=="passed" for r in receipts)\n',
 gold='def complete(revision,required,receipts):\n    latest={}\n    for r in receipts:\n        if r.get("revision")==revision and r.get("platform") in required:\n            latest[r["platform"]]=r\n    return bool(required) and all(p in latest and latest[p].get("status")=="passed" and isinstance(latest[p].get("artifact"),str) and bool(latest[p]["artifact"]) for p in required)\n',
 mutant='def complete(revision,required,receipts):\n    return bool(required) and all(any(r.get("revision")==revision and r.get("platform")==p and r.get("status")=="passed" and isinstance(r.get("artifact"),str) and bool(r["artifact"]) for r in receipts) for p in required)\n',
 tests='''a={'revision':'r1','platform':'linux','status':'passed','artifact':'a'}
b={'revision':'r1','platform':'win','status':'passed','artifact':'b'}
assert solution.complete('r1',['linux','win'],[a,b]) is True
assert solution.complete('r1',['linux','win'],[a]) is False
assert solution.complete('r2',['linux'],[a]) is False
assert solution.complete('r1',[],[a]) is False
for bad in ['',None,False,3]:
    assert solution.complete('r1',['linux'],[dict(a,artifact=bad)]) is False
assert solution.complete('r1',['linux'],[a,dict(a,status='failed')]) is False
assert solution.complete('r1',['linux'],[dict(a,status='failed'),a]) is True
receipts=[a,b]; before=[dict(r) for r in receipts]
solution.complete('r1',['linux','win'],receipts)
assert receipts==before
'''),
 'property-prefix-roundtrip':dict(domain='property',cluster='length-prefixed-codec-roundtrip',
 task='Repair roundtrip_ok(items,encoded). items is a list of strings; encoded is a string containing zero or more decimal length prefixes followed by a colon and exactly that many Unicode characters. Return True iff the entire encoded string decodes exactly to items, preserving order and duplicates. Prefixes must be nonempty ASCII digits; leading zeroes allowed. Reject malformed or trailing data. The empty list encodes as empty string. Do not mutate items.',
 buggy='def roundtrip_ok(items,encoded):\n    return all(s in encoded for s in items)\n',
 gold='def roundtrip_ok(items,encoded):\n    got=[]\n    i=0\n    while i<len(encoded):\n        j=encoded.find(":",i)\n        if j<0 or j==i or any(c not in "0123456789" for c in encoded[i:j]):\n            return False\n        n=int(encoded[i:j])\n        i=j+1\n        if n>len(encoded)-i:\n            return False\n        got.append(encoded[i:i+n])\n        i+=n\n    return got==items\n',
 mutant='def roundtrip_ok(items,encoded):\n    got=[]\n    i=0\n    while i<len(encoded):\n        j=encoded.find(":",i)\n        if j<0 or j==i or any(c not in "0123456789" for c in encoded[i:j]):\n            return False\n        n=int(encoded[i:j]);i=j+1\n        if n>len(encoded)-i:\n            return False\n        got.append(encoded[i:i+n]);i+=n\n    return set(got)==set(items)\n',
 tests='''for items,encoded in [([],''),([''],'0:'),(['a','a'],'1:a1:a'),(['a:b','中'],'3:a:b1:中'),(['x'],'01:x')]:
    before=list(items)
    assert solution.roundtrip_ok(items,encoded) is True
    assert items==before
for items,encoded in [([],'x'),(['a'],'1:a1:a'),(['b','a'],'1:a1:b'),(['a'],':a'),(['a'],'-1:a'),(['a'],'2:a'),(['a'],'１:a'),(['a'],'1:a!')]:
    assert solution.roundtrip_ok(items,encoded) is False
'''),
 'mcp-notification-dispatch':dict(domain='mcp',cluster='jsonrpc-request-notification-response',
 task='Repair reply(message,result). For this task message is a valid JSON-RPC 2.0 request or notification dict. If the key "id" is absent, return None: notifications receive no response. If "id" is present (including 0 or None), return exactly {"jsonrpc":"2.0","id":message["id"],"result":result}. Do not mutate message. This task assumes successful handling; error responses are out of scope.',
 buggy='def reply(message,result):\n    return {"jsonrpc":"2.0","id":message.get("id"),"result":result}\n',
 gold='def reply(message,result):\n    if "id" not in message:\n        return None\n    return {"jsonrpc":"2.0","id":message["id"],"result":result}\n',
 mutant='def reply(message,result):\n    if not message.get("id"):\n        return None\n    return {"jsonrpc":"2.0","id":message["id"],"result":result}\n',
 tests='''msg={'jsonrpc':'2.0','method':'tools/list'}; before=dict(msg)
assert solution.reply(msg,[]) is None
assert msg==before
for ident in [0,None,1,'request-1']:
    msg={'jsonrpc':'2.0','method':'tools/list','id':ident};before=dict(msg)
    result={'tools':[]}
    assert solution.reply(msg,result)=={'jsonrpc':'2.0','id':ident,'result':result}
    assert msg==before
''')}

def main():
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round190_development_projects'/name;folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            target=folder/filename
            if target.exists():assert target.read_text()==content
            else:target.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(new_scenes=4,model_generations=0,independent_review=0,validation_executions=12,traces=traces,
        implemented=dict(development=26,calibration=0,final=0),
        scope='author-written functional components; public development, not full Skill workflows',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (ROOT/'outputs/round190_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps(dict(new_scenes=4,validation_executions=12,passed=True)))

if __name__=='__main__':main()
