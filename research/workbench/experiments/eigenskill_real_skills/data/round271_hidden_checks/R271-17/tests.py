import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.unique_slugs([]) == []
assert solution.unique_slugs(['A', 'a', 'a-2', 'a']) == ['a', 'a-2', 'a-2-2', 'a-3']
assert solution.unique_slugs(['***', 'item', 'ITEM']) == ['item', 'item-2', 'item-3']
assert solution.unique_slugs(['One  Two', 'one-two']) == ['one-two', 'one-two-2']
