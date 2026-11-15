import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for b,w in [([],None),([(0,None)],None),([(1,2),(3,10)],8),([(0,None),(2,4)],4),([(2,-3),(1,6)],0),([(2,1.5),(2,2.5)],2)]:
    before=repr(b)
    assert solution.combined_mean(b)==w
    assert repr(b)==before

print('REGRESSION_PASS')
