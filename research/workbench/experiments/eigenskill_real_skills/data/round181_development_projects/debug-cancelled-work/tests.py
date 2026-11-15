import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.active_jobs([])==[]
assert solution.active_jobs([('b','queued'),('a','running')])==['a','b']
assert solution.active_jobs([('a','queued'),('a','cancelled')])==[]
assert solution.active_jobs([('a','running'),('a','done'),('a','queued')])==['a']
assert solution.active_jobs([('b','cancelled'),('a','done')])==[]

print('REGRESSION_PASS')
