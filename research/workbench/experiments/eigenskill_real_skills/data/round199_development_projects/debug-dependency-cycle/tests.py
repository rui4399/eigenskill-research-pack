import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for g,w in [({},False),({'a':['a']},True),({'a':['b'],'b':['a']},True),({'a':['c'],'b':['c']},False),({'a':['b','c'],'b':['c']},False),({'a':['missing']},False),({'a':[],'b':['c'],'c':['b']},True)]:
    before=repr(g)
    assert solution.has_cycle(g) is w
    assert repr(g)==before

print('REGRESSION_PASS')
