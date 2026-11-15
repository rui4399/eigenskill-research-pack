import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for n,u,d in [('item','store://items/{id}','Item details'),('日志','log://{id}',''),('static','x://fixed','fixed')]:
    assert solution.declaration(n,u,d)=={'name':n,'uriTemplate':u,'description':d}

print('REGRESSION_PASS')
