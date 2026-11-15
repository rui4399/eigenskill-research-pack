import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
cases=[(["a","a"],{"a"},set(),2,False),(["a","b"],{"a","b"},{"b"},2,False),(["a","x","b"],{"a","b"},set(),2,True),([],set(),set(),1,False),(["a"],{"a"},{"a"},1,False),(["x","a"],{"a"},{"x"},1,True)]
for s,t,r,k,expected in cases:
    saved=(list(s),set(t),set(r))
    assert solution.approved(s,t,r,k) is expected
    assert (s,t,r)==saved

print('REGRESSION_PASS')
