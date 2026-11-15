import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for m in [[[1]],[[1,2,3],[4,5,6]],[[1],[2],[3]],[[0,0],[0,0]],[[1,2]]]:
    before=[r[:] for r in m]
    t=solution.transpose(m)
    assert t==[list(col) for col in zip(*m)]
    assert solution.transpose(t)==m
    assert m==before
    t[0][0]='changed'
    assert m==before

print('REGRESSION_PASS')
