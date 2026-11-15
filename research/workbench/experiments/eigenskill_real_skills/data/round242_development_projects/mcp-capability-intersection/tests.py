import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
choices=[None,set(),{"v1"},{"v2"},{"v1","v2"}]
for spec in product(range(len(choices)),repeat=4):
    local={k:set(choices[i]) for k,i in zip(["a","b"],spec[:2]) if choices[i] is not None}
    remote={k:set(choices[i]) for k,i in zip(["a","b"],spec[2:]) if choices[i] is not None}
    saved=({k:set(v) for k,v in local.items()},{k:set(v) for k,v in remote.items()})
    expected={}
    for k in ["a","b"]:
        versions={v for v in ["v1","v2"] if v in local.get(k,set()) and v in remote.get(k,set())}
        if versions: expected[k]=versions
    result=solution.negotiate(local,remote)
    assert result==expected
    for versions in result.values(): versions.add("new")
    assert (local,remote)==saved

print('REGRESSION_PASS')
