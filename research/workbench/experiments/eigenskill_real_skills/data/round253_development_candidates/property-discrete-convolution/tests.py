import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
seqs=[list(s) for n in range(3) for s in product([-1,0,2],repeat=n)]
for a in seqs:
    for b in seqs:
        expected=[sum(a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)) for k in range(len(a)+len(b)-1)] if a and b else []
        candidates=[expected,expected+[0],list(reversed(expected)),[],[0]*len(expected)]
        if expected:
            bad=list(expected); bad[0]+=1; bad[-1]-=1; candidates.append(bad)
        for c in candidates:
            saved=(list(a),list(b),list(c))
            assert solution.valid_convolution(a,b,c) is (c==expected)
            assert (a,b,c)==saved

print('REGRESSION_PASS')
