import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.can_acquire(0,None,10,'a') is True
assert solution.can_acquire(9,'a',10,'a') is True
assert solution.can_acquire(9,'a',10,'b') is False
assert solution.can_acquire(10,'a',10,'b') is True
assert solution.can_acquire(11,'a',10,'b') is True

print('REGRESSION_PASS')
