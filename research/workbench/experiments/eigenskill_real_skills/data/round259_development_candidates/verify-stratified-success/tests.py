import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
from fractions import Fraction
cells=[(s,t) for t in range(4) for s in range(t+1)]
for size in range(3):
    for items in product(cells,repeat=size):
        for p,q in [(0,1),(1,2),(2,3),(1,1)]:
            groups=list(items); saved=list(groups)
            want=bool(groups) and all(t!=0 and Fraction(s,t)>=Fraction(p,q) for s,t in groups)
            assert solution.accepted(groups,p,q) is want and groups==saved
assert solution.accepted([(10**400-1,10**400)],1,1) is False
assert solution.accepted([(10**400,10**400)],1,1) is True
assert solution.accepted([(100,100),(0,1)],1,2) is False

print('REGRESSION_PASS')
