import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.conserved([],[],[]) is True
assert solution.conserved([2,1,2],[2,2],[1]) is True
assert solution.conserved([1,1,2],[1],[2,2]) is False
assert solution.conserved([1,1],[1],[]) is False
assert solution.conserved([1],[1],[1]) is False
a=[2,1,2]; b=[2,2]; c=[1]; solution.conserved(a,b,c)
assert a==[2,1,2] and b==[2,2] and c==[1]

print('REGRESSION_PASS')
