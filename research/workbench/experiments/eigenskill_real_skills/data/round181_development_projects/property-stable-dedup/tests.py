import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.valid_dedup([3,1,3,2],[3,1,2]) is True
assert solution.valid_dedup([3,1,3,2],[1,2,3]) is False
assert solution.valid_dedup([1,1],[1,1]) is False
assert solution.valid_dedup([],[]) is True
assert solution.valid_dedup([1],[]) is False
a=[2,1,2]; b=[2,1]; solution.valid_dedup(a,b); assert a==[2,1,2] and b==[2,1]

print('REGRESSION_PASS')
