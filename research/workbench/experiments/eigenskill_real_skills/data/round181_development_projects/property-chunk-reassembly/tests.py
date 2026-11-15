import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.valid_chunks([1,2,3],[[1,2],[3]],2) is True
assert solution.valid_chunks([1,2,3],[[1],[2,3]],2) is False
assert solution.valid_chunks([1,2],[[1,2],[]],2) is False
assert solution.valid_chunks([],[],2) is True
assert solution.valid_chunks([],[[]],2) is False
assert solution.valid_chunks([1,2],[[2,1]],2) is False
assert solution.valid_chunks([1,2],[[1,2]],1) is False

print('REGRESSION_PASS')
