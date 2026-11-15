import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.list_params(None,1)=={'limit':1}
assert solution.list_params('',2)=={'limit':2,'cursor':''}
assert solution.list_params('next:2',10)=={'limit':10,'cursor':'next:2'}
a=solution.list_params(None,1);a['extra']=3
assert solution.list_params(None,1)=={'limit':1}

print('REGRESSION_PASS')
