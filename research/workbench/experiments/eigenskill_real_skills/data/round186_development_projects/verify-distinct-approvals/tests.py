import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.approved('a','v2',[]) is False
assert solution.approved('a','v2',[('b','v2','approve'),('c','v2','approve')]) is True
assert solution.approved('a','v2',[('a','v2','approve'),('b','v2','approve')]) is False
assert solution.approved('a','v2',[('b','v2','approve'),('b','v2','approve')]) is False
assert solution.approved('a','v2',[('b','v1','approve'),('c','v2','approve')]) is False
v=[('b','v2','approve'),('c','v2','approve'),('b','v2','reject')]
assert solution.approved('a','v2',v) is False
assert v==[('b','v2','approve'),('c','v2','approve'),('b','v2','reject')]

print('REGRESSION_PASS')
