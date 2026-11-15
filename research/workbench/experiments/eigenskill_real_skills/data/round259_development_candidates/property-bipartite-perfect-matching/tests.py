import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
for n in range(4):
    possible=list(product(range(n),repeat=2))
    for mask in range(1<<len(possible)):
        edges=[e for k,e in enumerate(possible) if mask>>k&1]
        for seq in product(range(n),repeat=n):
            a=list(seq); saved=(list(edges),list(a))
            want=len(set(a))==n and all((i,r) in edges for i,r in enumerate(a))
            assert solution.valid_matching(n,edges,a) is want
            assert (edges,a)==saved
for a in [[],[0],[0,2],[-1,1],[0,1,2]]:
    assert solution.valid_matching(2,[(0,0),(1,1)],a) is False
assert solution.valid_matching(2,[(0,1),(1,0),(1,0)],[1,0]) is True

print('REGRESSION_PASS')
