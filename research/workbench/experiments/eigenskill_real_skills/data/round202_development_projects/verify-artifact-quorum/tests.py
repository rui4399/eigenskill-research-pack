import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for n,r,w in [(1,[],False),(1,[("a","x","approved")],True),(2,[("a","x","approved")]*2,False),(1,[("a","x","approved"),("a","x","rejected")],False),(1,[("a","x","approved"),("a","y","rejected")],True),(1,[("a","x","approved"),("a","x","pending")],True),(2,[("a","x","approved"),("b","x","approved")],True)]:
    assert solution.approved("x",n,r) is w

print('REGRESSION_PASS')
