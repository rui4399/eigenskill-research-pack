"""Posthoc py-fence alias diagnostic; preserve frozen strict scores and safety checks."""
import json,re,hashlib
from collections import Counter
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round179_project_repair import extract,grade

def normalize(raw):
    match=re.fullmatch(r'\s*```py[ \t]*\n(.*?)\n```\s*',raw,re.S)
    return match.group(1) if match else raw

def main():
    # Alias acceptance must not remove the original AST restrictions.
    assert extract(normalize('```py\ndef f():\n    return 1\n```')).startswith('def f')
    for raw in ('```py\nimport os\n```','```py\nx=open("x")\n```',
                'Explanation\n```py\nx=1\n```','```py\nx=1\n```\n```py\ny=2\n```'):
        try: extract(normalize(raw))
        except (ValueError,SyntaxError): pass
        else: raise AssertionError('unsafe or non-single container accepted')
    cases={**C171,**C173,**C181}
    path=ROOT/'outputs/round184_qwen25_development_matrix.jsonl'
    rows=[json.loads(s) for s in path.read_text().splitlines()]
    details=[]
    for row in rows:
        raw=normalize(row['raw_output']); result=None;error=None
        if raw==row['raw_output']: continue
        try: result=grade(cases[row['task']],raw)
        except (ValueError,SyntaxError) as exc:error=str(exc)
        details.append(dict(task=row['task'],condition=row['condition'],strict_success=row['success'],
            diagnostic_success=bool(result and result['exit_code']==0),execution=result,error=error))
    summary={}
    diagnostic={(r['task'],r['condition']):r['success'] for r in rows}
    for d in details:diagnostic[d['task'],d['condition']]=d['diagnostic_success']
    for condition in sorted({r['condition'] for r in rows}):
        strict=sum(r['success'] for r in rows if r['condition']==condition)
        delta=sum(int(d['diagnostic_success'])-int(d['strict_success']) for d in details if d['condition']==condition)
        improved=sum(diagnostic[t,condition] and not diagnostic[t,'none'] for t in cases)
        regressed=sum(diagnostic[t,'none'] and not diagnostic[t,condition] for t in cases)
        summary[condition]=dict(n=18,strict_success=strict,diagnostic_success=strict+delta,
            diagnostic_improved_vs_none=improved,diagnostic_regressed_vs_none=regressed)
    output=dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),records=len(rows),
        scope='posthoc diagnostic only; frozen strict scores unchanged; no new generations',
        parser_checks=5,alias_records=details,summary=summary)
    dest=ROOT/'outputs/round187_container_diagnostic.json'
    dest.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output))

if __name__=='__main__':main()
