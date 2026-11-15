import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for d,p,t,w in [({}, {},0,True),({}, {},-1,False),({"a":3,"b":4},{"a":[],"b":[]},4,True),({"a":3,"b":4},{"a":[],"b":["a"]},4,False),({"a":3,"b":4,"c":2},{"a":[],"b":[],"c":["a","b"]},6,True),({"a":3,"b":4,"c":2},{"a":[],"b":[],"c":["a","b"]},5,False)]:
    saved=dict(d); old={k:list(v) for k,v in p.items()}
    assert solution.meets_deadline(d,p,t)==w and d==saved and p==old

print('REGRESSION_PASS')
