import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for e,n,w in [(1,{"token":1,"progress":0},0),(1,{"token":True,"progress":2},None),(0,{"token":False,"progress":3},None),("1",{"token":1,"progress":4},None),("x",{"token":"x","progress":5},5),(0,{"progress":6},None)]:
    before=dict(n)
    assert solution.route(e,n)==w and n==before

print('REGRESSION_PASS')
