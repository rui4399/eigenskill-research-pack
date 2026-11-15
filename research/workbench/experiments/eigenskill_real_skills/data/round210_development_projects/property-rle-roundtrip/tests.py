import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for xs,w in [([],[]),([1],[(1,1)]),([1,1,2,1],[(1,2),(2,1),(1,1)]),([0,0,-1,-1],[(0,2),(-1,2)])]:
    before=list(xs)
    out=solution.runs(xs)
    assert out==w and xs==before
    assert [v for v,n in out for _ in range(n)]==xs
    assert all(n>0 for v,n in out)

print('REGRESSION_PASS')
