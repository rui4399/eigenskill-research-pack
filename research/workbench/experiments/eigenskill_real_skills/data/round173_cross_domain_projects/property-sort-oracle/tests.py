import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.valid_sort([3,1,1], [1,1,3]) is True
assert solution.valid_sort([3,1,1], [1,3]) is False
assert solution.valid_sort([3,1,1], [1,3,3]) is False
assert solution.valid_sort([1,2], [2,1]) is False
assert solution.valid_sort([1], []) is False
assert solution.valid_sort([], []) is True
a=[2,1]; b=[1,2]; solution.valid_sort(a,b); assert a == [2,1] and b == [1,2]

print('REGRESSION_PASS')
