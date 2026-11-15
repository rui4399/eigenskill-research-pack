import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
items = list(range(11))
assert solution.page(items, 1, 4) == [0,1,2,3]
assert solution.page(items, 2, 4) == [4,5,6,7]
assert solution.page(items, 3, 4) == [8,9,10]
assert solution.page(items, 4, 4) == []
assert solution.page([], 1, 4) == []
assert solution.page(items, 2, 1) == [1]

print('REGRESSION_PASS')
