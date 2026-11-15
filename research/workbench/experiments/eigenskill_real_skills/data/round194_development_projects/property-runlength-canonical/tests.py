import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for items,runs,want in [([],[],True),(['a','a','b'],[('a',2),('b',1)],True),(['a','a'],[('a',1),('a',1)],False),(['a'],[('a',True)],False),(['a'],[('b',1)],False),([],[('a',0)],False),(['a'],[('a',2)],False),(['a'],[('a',-1)],False)]:
    before=list(items);rr=list(runs)
    assert solution.canonical(items,runs) is want
    assert items==before and runs==rr

print('REGRESSION_PASS')
