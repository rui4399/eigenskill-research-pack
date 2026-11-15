import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.merge_intervals([(1, 2), (2, 3)]) == [(1, 2), (2, 3)]
assert solution.merge_intervals([(4, 8), (1, 5)]) == [(1, 8)]
