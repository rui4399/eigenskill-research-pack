import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
cases=[({}, {}, [],True),({"a":1},{"a":2},[],False),({"a":1},{"a":1,"b":9},["b"],True),({"a":0},{},["a"],False),({"a":1,"b":2},{"a":1,"b":3},["a"],False)]
for r,c,w,expected in cases:
    before=(dict(r),dict(c),list(w))
    assert solution.can_commit(r,c,w)==expected
    assert (r,c,w)==before

print('REGRESSION_PASS')
