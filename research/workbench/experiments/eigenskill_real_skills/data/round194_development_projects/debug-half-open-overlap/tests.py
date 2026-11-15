import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,b,want in [([0,2],[2,4],False),([0,3],[2,4],True),([1,1],[0,3],False),([3,1],[0,5],False),([-3,-1],[-2,0],True),([0,5],[2,2],False)]:
    aa=list(a);bb=list(b)
    assert solution.overlaps(a,b) is want
    assert solution.overlaps(b,a) is want
    assert a==aa and b==bb

print('REGRESSION_PASS')
