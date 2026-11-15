"""Four new authored development fixtures; no model outputs or relation review."""
import hashlib,json
from pathlib import Path
from round171_real_projects import ROOT,test_source
from round179_project_repair import grade

CASES={
 'debug-bounded-queue':dict(domain='debugging',cluster='queue-backpressure-atomicity',
  task='Repair enqueue(queue,item,capacity). queue is a list, capacity is a nonnegative integer. If len(queue)>=capacity, return False without modifying queue. Otherwise append exactly item and return True. Preserve existing order and the identity of queue.',
  buggy='def enqueue(queue,item,capacity):\n    queue.append(item)\n    return len(queue)<=capacity\n',
  gold='def enqueue(queue,item,capacity):\n    if len(queue)>=capacity:\n        return False\n    queue.append(item)\n    return True\n',
  mutant='def enqueue(queue,item,capacity):\n    if len(queue)>capacity:\n        return False\n    queue.append(item)\n    return True\n',
  tests='''q=[]; alias=q
assert solution.enqueue(q,'a',2) is True
assert q==['a'] and q is alias
assert solution.enqueue(q,'b',2) is True and q==['a','b']
assert solution.enqueue(q,'c',2) is False and q==['a','b']
q=[]; assert solution.enqueue(q,1,0) is False and q==[]
q=[1,2,3]; assert solution.enqueue(q,4,2) is False and q==[1,2,3]
'''),
 'verify-distinct-approvals':dict(domain='verification',cluster='independent-review-quorum',
  task='Repair approved(author,revision,votes). votes are chronological (reviewer,revision,decision) tuples, decision approve or reject. Only votes for the requested revision count. For each reviewer use their latest such vote. The author cannot count. Return True exactly when at least two distinct non-author reviewers have latest decision approve. Do not mutate votes.',
  buggy='def approved(author,revision,votes):\n    return sum(d=="approve" and r==revision for u,r,d in votes)>=2\n',
  gold='def approved(author,revision,votes):\n    latest={u:d for u,r,d in votes if r==revision and u!=author}\n    return sum(d=="approve" for d in latest.values())>=2\n',
  mutant='def approved(author,revision,votes):\n    return len({u for u,r,d in votes if r==revision and u!=author and d=="approve"})>=2\n',
  tests='''assert solution.approved('a','v2',[]) is False
assert solution.approved('a','v2',[('b','v2','approve'),('c','v2','approve')]) is True
assert solution.approved('a','v2',[('a','v2','approve'),('b','v2','approve')]) is False
assert solution.approved('a','v2',[('b','v2','approve'),('b','v2','approve')]) is False
assert solution.approved('a','v2',[('b','v1','approve'),('c','v2','approve')]) is False
v=[('b','v2','approve'),('c','v2','approve'),('b','v2','reject')]
assert solution.approved('a','v2',v) is False
assert v==[('b','v2','approve'),('c','v2','approve'),('b','v2','reject')]
'''),
 'property-bag-conservation':dict(domain='property',cluster='multiset-partition-conservation',
  task='Repair conserved(original,left,right). Inputs are integer lists. Return True exactly when left and right together contain every original occurrence exactly once, with no additional occurrences. Order is irrelevant and duplicates matter. Do not mutate any input.',
  buggy='def conserved(original,left,right):\n    return set(original)==set(left+right)\n',
  gold='def conserved(original,left,right):\n    return sorted(original)==sorted(left+right)\n',
  mutant='def conserved(original,left,right):\n    return len(original)==len(left)+len(right) and set(original)==set(left+right)\n',
  tests='''assert solution.conserved([],[],[]) is True
assert solution.conserved([2,1,2],[2,2],[1]) is True
assert solution.conserved([1,1,2],[1],[2,2]) is False
assert solution.conserved([1,1],[1],[]) is False
assert solution.conserved([1],[1],[1]) is False
a=[2,1,2]; b=[2,2]; c=[1]; solution.conserved(a,b,c)
assert a==[2,1,2] and b==[2,2] and c==[1]
'''),
 'mcp-structured-json-parity':dict(domain='mcp',cluster='structured-content-text-parity',
  task='Repair envelope(payload). payload is a JSON-compatible dict. Return exactly {"structuredContent":payload,"content":[{"type":"text","text":json.dumps(payload,ensure_ascii=False,sort_keys=True)}]}. Import json if needed. Text and structured payload must describe the same value. Do not mutate payload.',
  buggy='import json\ndef envelope(payload):\n    return {"structuredContent":payload,"content":[{"type":"text","text":"OK"}]}\n',
  gold='import json\ndef envelope(payload):\n    return {"structuredContent":payload,"content":[{"type":"text","text":json.dumps(payload,ensure_ascii=False,sort_keys=True)}]}\n',
  mutant='import json\ndef envelope(payload):\n    return {"structuredContent":payload,"content":[{"type":"text","text":json.dumps(payload)}]}\n',
  tests='''import json
for p in [{},{'z':1,'a':2},{'message':'完成','values':[1,True,None]}]:
    before=json.dumps(p)
    got=solution.envelope(p)
    assert got=={'structuredContent':p,'content':[{'type':'text','text':json.dumps(p,ensure_ascii=False,sort_keys=True)}]}
    assert json.loads(got['content'][0]['text'])==got['structuredContent']
    assert json.dumps(p)==before
''')}

def main():
    traces=[]; inventory=[]
    for name,c in CASES.items():
        p=ROOT/'data/round186_development_projects'/name
        p.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            target=p/filename
            if target.exists(): assert target.read_text()==content
            else: target.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
        inventory.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',independent_review=False))
    result=dict(new_scenes=4,model_generations=0,validation_executions=len(traces),inventory=inventory,traces=traces,
        scope='author-written functional components; not full workflows or independent benchmarks',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (ROOT/'outputs/round186_scenario_validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(new_scenes=4,validation_executions=12,passed=True)))

if __name__=='__main__': main()
