import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for rows,w in [([],"unsupported"),([("b","fail")],"unsupported"),([("a","pass"),("a","pass")],"pass"),([("a","fail")],"fail"),([("a","pass"),("a","fail"),("b","pass")],"conflict")]:
    before=list(rows)
    assert solution.verdict("a",rows)==w
    assert solution.verdict("a",list(reversed(rows)))==w and rows==before

print('REGRESSION_PASS')
