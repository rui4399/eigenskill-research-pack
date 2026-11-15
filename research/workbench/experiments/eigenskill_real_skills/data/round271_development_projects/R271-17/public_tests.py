import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.unique_slugs(['Hello World', 'hello world', 'Hello World']) == ['hello-world', 'hello-world-2', 'hello-world-3']
assert solution.unique_slugs(['', '!!!']) == ['item', 'item-2']
