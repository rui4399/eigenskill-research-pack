import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for items,encoded in [([],''),([''],'0:'),(['a','a'],'1:a1:a'),(['a:b','中'],'3:a:b1:中'),(['x'],'01:x')]:
    before=list(items)
    assert solution.roundtrip_ok(items,encoded) is True
    assert items==before
for items,encoded in [([],'x'),(['a'],'1:a1:a'),(['b','a'],'1:a1:b'),(['a'],':a'),(['a'],'-1:a'),(['a'],'2:a'),(['a'],'１:a'),(['a'],'1:a!')]:
    assert solution.roundtrip_ok(items,encoded) is False

print('REGRESSION_PASS')
