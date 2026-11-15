import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for a,b,want in [([],[],True),([],[1],False),([1,2,3,4],[3,4,1,2],True),([1,2,3,4],[1,3,2,4],False),([1,1,2],[1,2,2],False),([1,2,1,2],[2,1,2,1],True),([7],[7],True)]:
    x=list(a); y=list(b)
    assert solution.is_rotation(a,b)==want and a==x and b==y

print('REGRESSION_PASS')
