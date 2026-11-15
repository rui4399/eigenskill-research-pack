import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for xs,w in [([],[]),([(1,2),(2,4)],[(1,4)]),([(3,4),(1,2)],[(1,2),(3,4)]),([(1,9),(2,3)],[(1,9)]),([(0,0),(0,0)],[(0,0)]),([(-4,-1),(-2,2)], [(-4,2)])]:
    before=list(xs)
    y=solution.merge_intervals(xs)
    assert y==w and xs==before
    assert solution.merge_intervals(y)==y
    assert solution.merge_intervals(list(reversed(xs)))==y
    assert all(type(p) is tuple for p in y)

print('REGRESSION_PASS')
