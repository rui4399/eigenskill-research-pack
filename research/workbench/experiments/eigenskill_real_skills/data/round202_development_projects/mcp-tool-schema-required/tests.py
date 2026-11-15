import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for s,w in [({"type":"object","properties":{}},True),({"type":"object","properties":{"x":{}},"required":["x"]},True),({"type":"object","properties":{"x":{}},"required":["x","x"]},False),({"type":"object","properties":{},"required":["x"]},False),({"type":"object","properties":{1:{}}},False),({"type":"object","properties":{"x":1}},False),({"type":"object","properties":{},"required":"x"},False),({"type":"object"},False),(None,False)]:
    before=repr(s)
    assert solution.valid_schema(s) is w
    assert repr(s)==before

print('REGRESSION_PASS')
