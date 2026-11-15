import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
q=[]; alias=q
assert solution.enqueue(q,'a',2) is True
assert q==['a'] and q is alias
assert solution.enqueue(q,'b',2) is True and q==['a','b']
assert solution.enqueue(q,'c',2) is False and q==['a','b']
q=[]; assert solution.enqueue(q,1,0) is False and q==[]
q=[1,2,3]; assert solution.enqueue(q,4,2) is False and q==[1,2,3]

print('REGRESSION_PASS')
