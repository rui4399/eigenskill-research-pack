import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for xs,b,w in [([],0,0),([0,0],0,2),([2,3,0],5,3),([6,1],5,0),([2,4,1],5,1),([1,2,3],5,2)]:
    before=list(xs)
    assert solution.admitted(xs,b)==w and xs==before

print('REGRESSION_PASS')
