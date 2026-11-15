import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path('/work/solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.ingest('\tq\n') == 'q'
assert solution.export('Abc') == 'ABC'
