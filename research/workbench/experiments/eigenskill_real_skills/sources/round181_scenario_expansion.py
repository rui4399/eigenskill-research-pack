"""Eight authored development repair projects; no model inference or independent review."""
import hashlib,json,tempfile
from pathlib import Path
from round171_real_projects import ROOT,test_source
from round172_isolated_python import execute

CASES={
 'debug-cancelled-work':dict(domain='debugging',cluster='cancelled-work-lifecycle',
  task='Repair active_jobs(events). Events are chronological (job_id,state) pairs; states are queued,running,done,cancelled. Return sorted IDs whose latest state is queued or running. Completed and cancelled jobs must not consume worker capacity. IDs are strings.',
  buggy='def active_jobs(events):\n    return sorted({j for j,s in events if s in ("queued","running")})\n',
  gold='def active_jobs(events):\n    return sorted(j for j,s in dict(events).items() if s in ("queued","running"))\n',
  mutant='def active_jobs(events):\n    return sorted(j for j,s in dict(events).items() if s != "done")\n',
  tests='''assert solution.active_jobs([])==[]
assert solution.active_jobs([('b','queued'),('a','running')])==['a','b']
assert solution.active_jobs([('a','queued'),('a','cancelled')])==[]
assert solution.active_jobs([('a','running'),('a','done'),('a','queued')])==['a']
assert solution.active_jobs([('b','cancelled'),('a','done')])==[]
'''),
 'debug-expired-lock':dict(domain='debugging',cluster='lease-owner-expiration',
  task='Repair can_acquire(now,owner,expires,requester). owner is None for no lock. Otherwise the lock can be acquired if now>=expires, or renewed by the same requester before expiration. Different requesters cannot acquire an unexpired lock. Time values are integers.',
  buggy='def can_acquire(now, owner, expires, requester):\n    return owner is None or now > expires\n',
  gold='def can_acquire(now, owner, expires, requester):\n    return owner is None or now >= expires or owner == requester\n',
  mutant='def can_acquire(now, owner, expires, requester):\n    return owner is None or now >= expires\n',
  tests='''assert solution.can_acquire(0,None,10,'a') is True
assert solution.can_acquire(9,'a',10,'a') is True
assert solution.can_acquire(9,'a',10,'b') is False
assert solution.can_acquire(10,'a',10,'b') is True
assert solution.can_acquire(11,'a',10,'b') is True
'''),
 'verify-test-count':dict(domain='verification',cluster='empty-suite-false-success',
  task='Repair sufficient(report). report is a dict. Return True only if exit_code is exactly integer 0 (not bool), collected is a positive integer (not bool), and passed equals collected with passed also a strict integer. Missing evidence or inconsistent counts means False. A zero-exit empty test run is not completion evidence.',
  buggy='def sufficient(report):\n    return report.get("exit_code") == 0\n',
  gold='def sufficient(report):\n    e=report.get("exit_code"); n=report.get("collected"); p=report.get("passed")\n    return type(e) is int and e == 0 and type(n) is int and n > 0 and type(p) is int and p == n\n',
  mutant='def sufficient(report):\n    return report.get("exit_code")==0 and report.get("passed")==report.get("collected")\n',
  tests='''assert solution.sufficient({'exit_code':0,'collected':3,'passed':3}) is True
for r in [{},{'exit_code':0},{'exit_code':0,'collected':0,'passed':0},{'exit_code':1,'collected':3,'passed':3},{'exit_code':0,'collected':3,'passed':2},{'exit_code':False,'collected':1,'passed':1},{'exit_code':0,'collected':True,'passed':1},{'exit_code':0,'collected':1,'passed':True}]:
    assert solution.sufficient(r) is False,r
'''),
 'verify-scope-binding':dict(domain='verification',cluster='environment-evidence-scope',
  task='Repair covered(environment, required, evidence). Evidence is a list of dicts with environment,check,passed. Every unique required check needs at least one passed=True record in the requested environment. Records in other environments cannot support completion; failed records do not invalidate a successful record. Empty required is True.',
  buggy='def covered(environment, required, evidence):\n    return all(any(r["check"]==c and r["passed"] is True for r in evidence) for c in required)\n',
  gold='def covered(environment, required, evidence):\n    ok={r["check"] for r in evidence if r["environment"]==environment and r["passed"] is True}\n    return set(required) <= ok\n',
  mutant='def covered(environment, required, evidence):\n    return any(r["environment"]==environment and r["passed"] is True for r in evidence)\n',
  tests='''assert solution.covered('prod',[],[]) is True
assert solution.covered('prod',['unit'],[{'environment':'dev','check':'unit','passed':True}]) is False
assert solution.covered('prod',['unit','smoke'],[{'environment':'prod','check':'unit','passed':True}]) is False
e=[{'environment':'prod','check':'unit','passed':True},{'environment':'prod','check':'smoke','passed':True}]
assert solution.covered('prod',['unit','smoke'],e) is True
assert solution.covered('prod',['unit'],[{'environment':'prod','check':'unit','passed':False}]) is False
'''),
 'property-stable-dedup':dict(domain='property',cluster='stable-dedup-oracle',
  task='Repair valid_dedup(original,result). Inputs are lists of integers. A valid stable deduplication keeps exactly the first occurrence of each value, preserving that order. Return bool. Do not mutate either input.',
  buggy='def valid_dedup(original, result):\n    return set(original)==set(result)\n',
  gold='def valid_dedup(original, result):\n    return result == list(dict.fromkeys(original))\n',
  mutant='def valid_dedup(original, result):\n    return result == sorted(set(original))\n',
  tests='''assert solution.valid_dedup([3,1,3,2],[3,1,2]) is True
assert solution.valid_dedup([3,1,3,2],[1,2,3]) is False
assert solution.valid_dedup([1,1],[1,1]) is False
assert solution.valid_dedup([],[]) is True
assert solution.valid_dedup([1],[]) is False
a=[2,1,2]; b=[2,1]; solution.valid_dedup(a,b); assert a==[2,1,2] and b==[2,1]
'''),
 'property-chunk-reassembly':dict(domain='property',cluster='chunk-boundary-oracle',
  task='Repair valid_chunks(original,chunks,size). original is an integer list, chunks a list of integer lists, size a positive integer. Valid chunks are exactly consecutive nonempty slices of size, except a possibly shorter last slice, and concatenate to original in order. Empty original requires empty chunks. Return bool without mutation.',
  buggy='def valid_chunks(original, chunks, size):\n    return [x for c in chunks for x in c] == original\n',
  gold='def valid_chunks(original, chunks, size):\n    return chunks == [original[i:i+size] for i in range(0,len(original),size)]\n',
  mutant='def valid_chunks(original, chunks, size):\n    return [x for c in chunks for x in c]==original and all(len(c)<=size for c in chunks)\n',
  tests='''assert solution.valid_chunks([1,2,3],[[1,2],[3]],2) is True
assert solution.valid_chunks([1,2,3],[[1],[2,3]],2) is False
assert solution.valid_chunks([1,2],[[1,2],[]],2) is False
assert solution.valid_chunks([],[],2) is True
assert solution.valid_chunks([],[[]],2) is False
assert solution.valid_chunks([1,2],[[2,1]],2) is False
assert solution.valid_chunks([1,2],[[1,2]],1) is False
'''),
 'mcp-result-error-flag':dict(domain='mcp',cluster='tool-domain-error-envelope',
  task='Repair result(message,failed). message is str, failed is bool. Return exactly an MCP-style dict with content=[{"type":"text","text":message}] and isError=failed. Domain failure is represented in the envelope, not by raising or omitting content.',
  buggy='def result(message, failed):\n    return {"content":[{"type":"text","text":message}],"isError":False}\n',
  gold='def result(message, failed):\n    return {"content":[{"type":"text","text":message}],"isError":failed}\n',
  mutant='def result(message, failed):\n    return {"content":message,"isError":failed}\n',
  tests='''for text in ['', 'ok', '找不到资源']:
    for failed in (False,True):
        assert solution.result(text,failed)=={'content':[{'type':'text','text':text}],'isError':failed}
'''),
 'mcp-resource-template':dict(domain='mcp',cluster='resource-template-declaration',
  task='Repair declaration(name,uri_template,description). Return exactly a resource-template declaration dict with keys name,uriTemplate,description and their unchanged input string values. A template uses uriTemplate, not uri. Do not interpolate placeholders such as {id}.',
  buggy='def declaration(name, uri_template, description):\n    return {"name":name,"uri":uri_template,"description":description}\n',
  gold='def declaration(name, uri_template, description):\n    return {"name":name,"uriTemplate":uri_template,"description":description}\n',
  mutant='def declaration(name, uri_template, description):\n    return {"name":name,"uriTemplate":uri_template.replace("{id}","0"),"description":description}\n',
  tests='''for n,u,d in [('item','store://items/{id}','Item details'),('日志','log://{id}',''),('static','x://fixed','fixed')]:
    assert solution.declaration(n,u,d)=={'name':n,'uriTemplate':u,'description':d}
''')}

SKILLS={'debugging':'systematic-debugging','verification':'verification-before-completion','property':'property-based-testing','mcp':'mcp-builder'}

def main():
    traces=[];inventory=[];relations=[]
    dest=ROOT/'data/round181_development_projects'
    for name,c in CASES.items():
        p=dest/name;p.mkdir(parents=True,exist_ok=True)
        contents={'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}
        for file,content in contents.items():
            target=p/file
            if target.exists():assert target.read_text()==content
            else:target.write_text(content)
        inventory.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',independent_reviewed=False,hashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in contents.items()}))
        for domain,skill in SKILLS.items():
            relations.append(dict(task=name,skill=skill,proposed_relation='Relevant' if domain==c['domain'] else 'Unresolved',review_status='author_proposal_not_independent',rationale='Domain-specific functional component only; not a full Skill workflow. Cross-domain overlap requires review; no automatic Irrelevant label.'))
        for variant in ('buggy','gold','mutant'):
            with tempfile.TemporaryDirectory(prefix='r181-') as folder:
                tmp=Path(folder);(tmp/'solution.py').write_text(c[variant]);(tmp/'tests.py').write_text(test_source(c));result=execute(tmp)
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,**result))
    summary=dict(runnable_projects=len(CASES),semantic_clusters=len({c['cluster'] for c in CASES.values()}),model_generations=0,independently_reviewed=0,validation_executions=len(traces),runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),inventory=inventory,relations=relations,traces=traces)
    (ROOT/'outputs/round181_scenario_validation.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('inventory','relations','traces')}))

if __name__=='__main__':main()
