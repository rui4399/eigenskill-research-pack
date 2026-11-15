import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
base={'jsonrpc':'2.0','method':'tools/list'}
for v,w in [(base,True),(dict(base,id=None),True),(dict(base,id=0,params=[]),True),(dict(base,id='',params={}),True),(dict(base,id=True),False),(dict(base,id=1.0),False),(dict(base,id=[]),False),(dict(base,params=None),False),(dict(base,method=''),False),(None,False)]:
    before=repr(v)
    assert solution.valid_request(v) is w
    assert repr(v)==before

print('REGRESSION_PASS')
