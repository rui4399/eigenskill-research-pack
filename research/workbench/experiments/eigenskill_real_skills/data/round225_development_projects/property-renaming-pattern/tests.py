import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,b,w in [([],[],True),(["a"],[],False),(["a","b","a"],["x","y","x"],True),(["a","b","a"],["x","x","y"],False),(["a","b"],["x","x"],False),(["a","a"],["x","y"],False),(["a","b","c","a"],["q","r","s","q"],True)]:
    x=list(a); y=list(b)
    assert solution.same_pattern(a,b)==w and a==x and b==y

print('REGRESSION_PASS')
