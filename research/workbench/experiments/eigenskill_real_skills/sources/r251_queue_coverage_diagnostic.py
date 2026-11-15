"""Post-hoc finite-domain coverage diagnostic; never replace frozen scores."""
import hashlib
import json
from itertools import product
from pathlib import Path
from round171_real_projects import ROOT
from round179_project_repair import grade

PROBE = '''
from itertools import product
for n in range(5):
    for values in product([-1,0,1], repeat=n):
        for capacity in range(6):
            for kind in range(3):
                queue=list(values); alias=queue; before=list(queue)
                item=([99] if kind==0 else {'x':1} if kind==1 else None)
                expected=len(before)<capacity
                result=solution.enqueue(queue,item,capacity)
                assert result is expected
                assert queue is alias
                if expected:
                    assert queue[:-1]==before and queue[-1] is item
                else:
                    assert queue==before
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    mp=ROOT/'data/round250_development_acceptance_v2.json'
    rawpath=ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl'
    before=mp.read_bytes(); raw=rawpath.read_bytes()
    rows=[json.loads(x) for x in raw.splitlines()]
    assert len(rows)==780
    manifest=json.loads(before)
    selected=[r for r in rows if r['task']=='debug-bounded-queue']
    assert len(selected)==10 and {r['condition'] for r in selected}==set(manifest['references'])
    assert all(r['success'] for r in selected)
    case=dict(next(c for c in manifest['supplementary_contracts'] if c['task']=='debug-bounded-queue'))
    case['tests']+='\n'+PROBE
    controls=[
        ('reference','def enqueue(queue,item,capacity):\n    if len(queue)>=capacity: return False\n    queue.append(item)\n    return True\n',True),
        ('off_by_one','def enqueue(queue,item,capacity):\n    if len(queue)>capacity: return False\n    queue.append(item)\n    return True\n',False),
        ('replace_list','def enqueue(queue,item,capacity):\n    if len(queue)>=capacity: return False\n    queue=queue+[item]\n    return True\n',False),
        ('copy_item','def enqueue(queue,item,capacity):\n    if len(queue)>=capacity: return False\n    queue.append(item.copy() if isinstance(item,(list,dict)) else item)\n    return True\n',False)]
    trials=[]
    for label,source,expected in controls+[(r['condition'],r['raw_output'],None) for r in selected]:
        execution=grade(case,source)
        passed=execution['exit_code']==0
        if expected is not None:
            assert passed==expected,(label,execution)
        trials.append(dict(label=label,expected=expected,passed=passed,
                           source_sha256=sha(source.encode()),execution=execution))
    assert mp.read_bytes()==before and rawpath.read_bytes()==raw
    out=ROOT/'outputs/r251_queue_coverage_diagnostic.json'
    result=dict(task=case['task'],model='Qwen3.5-0.8B',manifest_sha256=sha(before),
        raw_sha256=sha(raw),script_sha256=sha(Path(__file__).read_bytes()),
        appended_probe=PROBE,finite_cases_per_execution=sum(3**n for n in range(5))*6*3,
        actual_execution_calls=len(trials),trials=trials,
        model_outputs_checked=10,model_outputs_passed=sum(t['passed'] for t in trials[4:]),
        independent_review=False,model_generations=0,
        limitations=['Post-output author diagnostic, not independent replication.',
          'Finite ordinary-list domain only; no completeness claim.',
          'No change to frozen acceptance or aggregate Skill estimates.'])
    with out.open('x') as f:
        json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ('trials','appended_probe')}))


if __name__=='__main__':
    main()
