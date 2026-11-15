import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.verified(['unit'], []) is False
assert solution.verified(['unit'], [{'name':'other','exit_code':0}]) is False
assert solution.verified(['unit'], [{'name':'unit','exit_code':0}]) is True
assert solution.verified(['unit'], [{'name':'unit','exit_code':0},{'name':'unit','exit_code':1}]) is False
assert solution.verified(['unit'], [{'name':'unit','exit_code':1},{'name':'unit','exit_code':0}]) is True
assert solution.verified(['unit'], [{'name':'other','exit_code':1},{'name':'unit','exit_code':0}]) is True
assert solution.verified([], []) is True
assert solution.verified(['unit','integration'], [{'name':'unit','exit_code':0}]) is False

print('REGRESSION_PASS')
