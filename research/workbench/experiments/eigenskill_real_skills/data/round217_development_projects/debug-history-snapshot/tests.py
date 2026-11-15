import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
old={"old":[9]}; h=[old]; c={"a":[1],"b":[]}
assert solution.remember(h,c) is None
assert len(h)==2 and h[0] is old and c=={"a":[1],"b":[]}
c["a"].append(2); c["b"].append(3); c["new"]=[]
assert h[1]=={"a":[1],"b":[]}
h[1]["a"].append(7)
assert c["a"]==[1,2]
assert solution.remember(h,{}) is None and h[-1]=={}

print('REGRESSION_PASS')
