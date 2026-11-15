import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.can_complete('r2', {'revision':'r2','exit_code':0,'artifact_sha256':'abc'}) is True
assert solution.can_complete('r2', {'revision':'r1','exit_code':0,'artifact_sha256':'abc'}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':1,'artifact_sha256':'abc'}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':0}) is False
assert solution.can_complete('r2', {}) is False
assert solution.can_complete('r2', {'revision':'r2','exit_code':0,'artifact_sha256':''}) is False

print('REGRESSION_PASS')
