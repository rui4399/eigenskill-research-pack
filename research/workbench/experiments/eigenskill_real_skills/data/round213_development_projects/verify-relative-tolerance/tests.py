import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,e,at,rt,w in [(105,100,1,.05,True),(106,100,1,.05,False),(0,0,0,0,True),(.1,0,.1,0,True),(2,1,0,.5,False),(-105,-100,0,.05,True)]:
    assert solution.accepted(a,e,at,rt) is w

print('REGRESSION_PASS')
