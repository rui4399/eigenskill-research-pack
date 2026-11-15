import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.valid_partition([1,3,3], [3,3], [1], 3) is True
assert solution.valid_partition([1,3,3], [1,3], [3], 3) is False
assert solution.valid_partition([1,3,3], [3], [1], 3) is False
assert solution.valid_partition([1,3,3], [3,4], [1], 3) is False
assert solution.valid_partition([], [], [], 0) is True
assert solution.valid_partition([-1,0,1], [0,1], [-1], 0) is True

print('REGRESSION_PASS')
