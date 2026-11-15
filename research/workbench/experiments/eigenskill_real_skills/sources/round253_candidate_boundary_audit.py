"""Separate author boundary audit; do not edit candidate or live manifests."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT
from round179_project_repair import grade
from round253_development_candidates import CASES

PROBES = {
 'debug-simultaneous-diffusion': '''
values=[10**80,-7,3,0,11,-10**80,9]
saved=list(values)
expected=[-7,10**80+3,-7+0,3+11,-10**80,20,-10**80]
result=solution.diffuse(values)
assert result==expected and result is not values and values==saved
''',
 'verify-rounded-display-evidence': '''
# For real x in [r-1,r+1), every x<=limit iff r+1<=limit.
# When limit=r, x=r+1/2 is a counterexample; equality at the
# excluded upper endpoint still certifies the entire interval.
for reading in [-10**80,10**80]:
    assert solution.certified(reading,reading) is False
    assert solution.certified(reading,reading+1) is True
    assert solution.certified(reading,reading+2) is True
    assert solution.certified(reading,reading-1) is False
''',
 'property-discrete-convolution': '''
# Explicit longer, asymmetric coefficient example, beyond length-2 tests.
a=[1,2,3]; b=[4,5,6]; expected=[4,13,28,27,18]
for c in [expected,[4,13,27,28,18],expected+[0],expected[:-1]]:
    saved=(list(a),list(b),list(c))
    assert solution.valid_convolution(a,b,c) is (c==expected)
    assert (a,b,c)==saved
big=10**80
assert solution.valid_convolution([big,-big],[2,3],[2*big,big,-3*big]) is True
''',
 'mcp-local-argument-presence': '''
for key in ['', '\\u03bb', 'missing']:
    args={key:0,'other':7}; saved=dict(args)
    assert solution.resolve(args,key,99,False)==(True,0)
    assert args==saved
    args={key:None}; saved=dict(args)
    assert solution.resolve(args,key,99,False)==(False,None)
    assert args==saved
assert solution.resolve({'other':1},'',False,False)==(True,False)
''',
}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    target=ROOT/'outputs/round253_candidate_boundary_audit.json'
    assert not target.exists()
    protected=[ROOT/'data/round250_development_acceptance_v2.json',
               ROOT/'sources/round253_development_candidates.py']
    before={str(p.relative_to(ROOT)):sha(p) for p in protected}
    traces=[]
    for name,probe in PROBES.items():
        case=dict(CASES[name],tests=CASES[name]['tests']+'\n'+probe)
        for variant in ('gold','buggy','mutant'):
            result=grade(case,case[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,execution=result))
    assert all(sha(ROOT/p)==h for p,h in before.items())
    payload=dict(scope='Author public development boundary audit, not independent review or inference',
                 protected_sha256=before,appended_probes=PROBES,traces=traces,
                 executions=len(traces),reference_passes=4,negative_rejections=8,
                 model_generations=0,independent_review=False)
    target.write_text(json.dumps(payload,indent=2)+'\n')
    print(json.dumps({k:v for k,v in payload.items() if k not in ('traces','appended_probes','protected_sha256')}))

if __name__=='__main__': main()
