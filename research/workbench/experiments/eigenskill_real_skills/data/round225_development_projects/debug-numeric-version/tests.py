import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,b,w in [("1.10","1.2",1),("1","1.0.0",0),("01.002","1.2",0),("0.9","1",-1),("2.0.1","2",1),("0","0.0",0)]:
    assert solution.compare(a,b)==w
    assert solution.compare(b,a)==-w

print('REGRESSION_PASS')
