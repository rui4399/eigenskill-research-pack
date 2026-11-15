"""Post-output single-task diagnostic; no inference or frozen-protocol changes."""
import hashlib
import json
from round171_real_projects import ROOT
from round179_project_repair import grade

def main():
    path = ROOT/'outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl'
    raw = path.read_bytes()
    captured = raw[:raw.rfind(b'\n')+1]
    rows = [json.loads(x) for x in captured.splitlines()]
    selected = [r for r in rows if r['task'] == 'verify-relative-tolerance']
    assert len(selected) == 10, 'Wait for all frozen conditions'
    manifest = json.loads((ROOT/'data/round250_development_acceptance_v2.json').read_text())
    case = next(c for c in manifest['supplementary_contracts'] if c['task']=='verify-relative-tolerance')
    results = []
    reference = 'def accepted(actual,expected,atol,rtol):\n    return abs(actual-expected)<=max(atol,rtol*abs(expected))\n'
    original = 'def accepted(actual,expected,atol,rtol):\n    return abs(actual-expected)<=atol\n'
    for label, source in [('contract_reference', reference), ('original_bug', original)] + [(r['condition'], r['raw_output']) for r in selected]:
        result = grade(case, source)
        results.append(dict(condition=label, source=source, success=result['exit_code']==0, execution=result))
    assert results[0]['success'] and not results[1]['success']
    assert all(a['success']==b['success'] for a,b in zip(results[2:],selected))
    report = dict(captured_records=len(rows), captured_sha256=hashlib.sha256(captured).hexdigest(),
                  execution_calls=len(results), results=results,
                  scope='Post-output public development single-task diagnostic; no aggregate Skill inference; no protocol modification')
    target = ROOT/'outputs/round263_tolerance_diagnostic.json'
    with target.open('x') as f:
        json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='results'}))

if __name__=='__main__':
    main()
