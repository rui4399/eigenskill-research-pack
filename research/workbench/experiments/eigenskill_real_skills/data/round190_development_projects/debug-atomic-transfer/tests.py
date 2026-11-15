import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for src,dst,amt in [('a','b',6),('a','z',1),('z','a',1),('a','b',0),('a','b',-1),('a','a',6),('z','z',1)]:
    b={'a':5,'b':2}; before=dict(b)
    assert solution.transfer(b,src,dst,amt) is False
    assert b==before
b={'a':5,'b':2}; alias=b
assert solution.transfer(b,'a','b',5) is True
assert b=={'a':0,'b':7} and b is alias
assert solution.transfer(b,'b','b',7) is True
assert b=={'a':0,'b':7}

print('REGRESSION_PASS')
