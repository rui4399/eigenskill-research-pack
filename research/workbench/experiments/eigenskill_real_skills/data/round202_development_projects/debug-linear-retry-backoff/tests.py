import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,b,c,j,w in [(0,2,20,0,2),(3,2,20,0,16),(5,2,20,3,23),(0,8,4,2,6),(2,0,10,1,1),(2,0.5,10,0.25,2.25)]:
    assert solution.retry_delay(a,b,c,j)==w

print('REGRESSION_PASS')
