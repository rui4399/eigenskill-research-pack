import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
base={"jsonrpc":"2.0","method":"tools/list"}
assert solution.request_id(base)==(False,None)
for v in [0,-1,"","abc"]:
    assert solution.request_id(dict(base,id=v))==(True,v)
for x in [None,{},dict(base,method=""),dict(base,jsonrpc="1.0"),dict(base,id=True),dict(base,id=False),dict(base,id=None),dict(base,id=1.5)]:
    try:
        solution.request_id(x)
    except ValueError:
        pass
    else:
        assert False,"invalid request accepted"

print('REGRESSION_PASS')
