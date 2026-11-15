import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
d='a1'*32
r={'revision':'r1','status':'passed','digest':d};before=dict(r)
assert solution.verified('r1',d,r) is True
assert r==before
for bad in [dict(r,revision='r0'),dict(r,status='pending'),dict(r,digest='b'*64),{}]:
    assert solution.verified('r1',d,bad) is False
for bad in ['', 'A'*64, 'g'*64, 'a'*63, 'a'*65, None, 7]:
    assert solution.verified('r1',bad,dict(r,digest=bad)) is False

print('REGRESSION_PASS')
