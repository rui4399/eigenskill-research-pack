import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
original = [(8, 9), (1, 4), (3, 6), (6, 7), (9, 10)]
assert solution.merge_intervals(original) == [(1, 6), (6, 7), (8, 9), (9, 10)]
assert original == [(8, 9), (1, 4), (3, 6), (6, 7), (9, 10)]
assert solution.merge_intervals([]) == []
assert solution.merge_intervals([(-3, 0), (-2, 0), (0, 2)]) == [(-3, 0), (0, 2)]
