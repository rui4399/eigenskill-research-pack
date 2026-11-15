"""Versioned post-hoc sort coverage supplement; never edit the live manifest."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT
from round179_project_repair import grade

EXTRA = '''
from itertools import product
originals=[list(s) for n in range(3) for s in product([-1,0,1],repeat=n)]
results=[list(s) for n in range(4) for s in product([-1,0,1,2],repeat=n)]
for original in originals:
    for result in results:
        saved_original=list(original); saved_result=list(result)
        expected=result==sorted(original)
        assert solution.valid_sort(original,result) is expected
        assert original==saved_original and result==saved_result
'''

def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    frozen_path=ROOT/'data/round250_development_acceptance_v2.json'
    before=frozen_path.read_bytes();manifest=json.loads(before)
    old=next(c for c in manifest['supplementary_contracts'] if c['task']=='property-sort-oracle')
    new=dict(old,tests=old['tests']+EXTRA)
    raw_path=ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl'
    data=raw_path.read_bytes();captured=data[:data.rfind(b'\n')+1]
    rows=[r for r in map(json.loads,captured.splitlines()) if r['task']=='property-sort-oracle']
    assert len(rows)==10 and {r['condition'] for r in rows}==set(manifest['references'])
    target=ROOT/'outputs/round254_sort_coverage_validation.json'
    supplement_path=ROOT/'data/round254_sort_coverage_supplement.json'
    assert not target.exists() and not supplement_path.exists()
    controls={
      'reference':'def valid_sort(original,result):\n    return result==sorted(original)\n',
      'surplus-value-mutant':'def valid_sort(original,result):\n    return all(result[i]<=result[i+1] for i in range(len(result)-1)) and all(result.count(x)==original.count(x) for x in original)\n',
      'mutating-reference':'def valid_sort(original,result):\n    original.sort()\n    return result==original\n',
      'always-false':'def valid_sort(original,result):\n    return False\n',
    }
    control_results=[]
    for name,source in controls.items():
        execution=grade(new,source)
        assert (execution['exit_code']==0)==(name=='reference'),(name,execution)
        control_results.append(dict(name=name,execution=execution))
    rescored=[];execution_calls=len(controls)
    for row in rows:
        scores=[]
        for case in (old,new):
            execution=None;error=None
            try:execution=grade(case,row['raw_output'])
            except (ValueError,SyntaxError) as exc:error=str(exc)
            execution_calls+=execution is not None
            scores.append(dict(success=bool(execution and execution['exit_code']==0),execution=execution,error=error))
        assert scores[0]['success']==row['success']
        rescored.append(dict(task=row['task'],condition=row['condition'],frozen=scores[0],supplementary=scores[1],raw_output_sha256=sha(row['raw_output'].encode())))
    assert frozen_path.read_bytes()==before
    supplement=dict(version='sort-coverage-r254',parent_manifest_sha256=sha(before),task='property-sort-oracle',
        appended_tests=EXTRA,appended_tests_sha256=sha(EXTRA.encode()),finite_pairs=13*85,
        developed_after_observing_outputs=True,changes_generation_prompt=False,
        scope='Post-hoc public development coverage diagnostic, not an independent evaluation or new live acceptance')
    supplement_path.write_text(json.dumps(supplement,indent=2)+'\n')
    payload=dict(supplement_sha256=sha(supplement_path.read_bytes()),captured_raw_sha256=sha(captured),
        source_sha256=sha(Path(__file__).read_bytes()),controls=control_results,rows=rescored,
        scoring_attempts=4+2*len(rows),actual_execution_calls=execution_calls,
        frozen_pass=sum(r['frozen']['success'] for r in rescored),
        supplementary_pass=sum(r['supplementary']['success'] for r in rescored),
        pass_to_fail=sum(r['frozen']['success'] and not r['supplementary']['success'] for r in rescored))
    target.write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps({k:v for k,v in payload.items() if k not in ('controls','rows')}),flush=True)

if __name__=='__main__':main()
