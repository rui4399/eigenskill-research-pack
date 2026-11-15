"""Diagnose surplus-value coverage without rewriting the live acceptance."""
import hashlib,json
from round171_real_projects import ROOT
from round179_project_repair import grade

def main():
    raw=ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl'
    data=raw.read_bytes();captured=data[:data.rfind(b'\n')+1]
    manifest_path=ROOT/'data/round250_development_acceptance_v2.json'
    manifest_bytes=manifest_path.read_bytes()
    manifest=json.loads(manifest_bytes)
    case=next(c for c in manifest['supplementary_contracts'] if c['task']=='property-sort-oracle')
    augmented=dict(case)
    augmented['tests']=case['tests']+'\nassert solution.valid_sort([1],[1,2]) is False\nassert solution.valid_sort([],[2]) is False\n'
    traces=[]
    for row in map(json.loads,captured.splitlines()):
        if row['task']!='property-sort-oracle' or not row['success']:continue
        old=grade(case,row['raw_output']);new=grade(augmented,row['raw_output'])
        assert old['exit_code']==0
        traces.append(dict(condition=row['condition'],raw_output_sha256=hashlib.sha256(row['raw_output'].encode()).hexdigest(),frozen=old,supplementary=new))
    gold='def valid_sort(original,result):\n    return result==sorted(original)\n'
    control=grade(augmented,gold);assert control['exit_code']==0
    assert traces and any(r['supplementary']['exit_code']!=0 for r in traces)
    assert manifest_path.read_bytes()==manifest_bytes
    target=ROOT/'outputs/round253_sort_surplus_probe.json';assert not target.exists()
    target.write_text(json.dumps(dict(scope='Diagnostic only; frozen scores unchanged; public development, not independent review',
        captured_sha256=hashlib.sha256(captured).hexdigest(),manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        appended_tests=augmented['tests'][len(case['tests']):],reference_execution=control,traces=traces),indent=2)+'\n')
    print(json.dumps(dict(success_outputs_replayed=len(traces),supplementary_rejected=sum(r['supplementary']['exit_code']!=0 for r in traces),reference_passed=True,actual_executions=2*len(traces)+1)))

if __name__=='__main__':main()
