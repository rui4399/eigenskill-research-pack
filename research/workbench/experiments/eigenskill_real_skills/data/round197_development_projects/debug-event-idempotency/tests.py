import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for events,want in [([],0),([('x',3)],3),([('x',3),('x',3)],3),([('x',0),('x',9)],0),([('x',4),('y',-2),('x',-7)],2),([('',-3),('',5),('z',2)],-1)]:
    before=list(events)
    assert solution.replay(events)==want
    assert events==before

print('REGRESSION_PASS')
