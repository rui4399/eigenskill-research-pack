import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
segments=[(a,b) for a in range(-1,4) for b in range(a,4)]
for start,end in [(0,0),(0,1),(0,3),(1,3)]:
    for n in range(3):
        for seq in product(segments,repeat=n):
            evidence=list(seq); saved=list(evidence)
            expected=all(any(a<=k and b>=k+1 for a,b in evidence) for k in range(start,end))
            assert solution.covered(start,end,evidence) is expected
            assert evidence==saved
assert solution.covered(0,3,[(2,3),(0,1),(1,2)]) is True
assert solution.covered(0,3,[(0,1),(0,1),(2,3)]) is False

print('REGRESSION_PASS')
