import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for q,rs,w in [(1,[],False),(1,[("r","a","pass")],True),(2,[("r","a","pass")]*2,False),(2,[("r","a","pass"),("r","b","pass")],True),(1,[("r","a","pass"),("r","b","fail")],False),(1,[("x","b","fail"),("r","a","pass")],True)]:
    assert solution.approved("r",q,rs) is w

print('REGRESSION_PASS')
