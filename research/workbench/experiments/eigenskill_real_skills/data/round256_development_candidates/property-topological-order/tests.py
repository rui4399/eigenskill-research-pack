import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import permutations, product
for n in range(4):
    possible=list(product(range(n),repeat=2))
    for mask in range(1<<len(possible)):
        edges=[e for i,e in enumerate(possible) if mask>>i&1]
        for seq in permutations(range(n)):
            order=list(seq); saved=(list(edges),list(order))
            expected=all(order.index(u)<order.index(v) for u,v in edges)
            assert solution.valid_order(n,edges,order) is expected
            assert (edges,order)==saved
for bad in [[],[0],[0,0],[0,2],[-1,1],[0,1,2]]:
    assert solution.valid_order(2,[],bad) is False
assert solution.valid_order(2,[(1,0),(1,0)],[1,0]) is True

print('REGRESSION_PASS')
