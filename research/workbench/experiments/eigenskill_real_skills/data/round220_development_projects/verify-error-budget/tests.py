import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for req,obs,limit,want in [(set(),{},0,False),({"a"},{},0,False),({"a"},{"a":(0,0)},0,False),({"a","b"},{"a":(1,1),"b":(0,999)},1000,True),({"a","b"},{"a":(1,1),"b":(0,999)},999,False),({"a"},{"a":(1,3),"extra":(0,100000)},333333,False),({"a"},{"a":(1,4)},250000,True),({"a"},{"a":(0,7)},0,True)]:
    saved=dict(obs); names=set(req)
    assert solution.acceptable(req,obs,limit)==want and obs==saved and req==names

print('REGRESSION_PASS')
