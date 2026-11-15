import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
cases=[([],""),([""],"/"),(["a","b"],"/a/b"),(["a/b","~"],"/a~1b/~0"),(["~1","/"," "],"/~01/~1/ "),(["", ""],"//")]
for parts,expected in cases:
    saved=list(parts)
    assert solution.pointer(parts)==expected
    assert parts==saved

print('REGRESSION_PASS')
