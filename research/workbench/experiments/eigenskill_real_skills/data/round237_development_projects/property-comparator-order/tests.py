import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
def ascending(x,y): return (x>y)-(x<y)
def descending(x,y): return (x<y)-(x>y)
def cyclic(x,y): return 0 if x==y else (-1 if (y-x)%3==1 else 1)
for values in [[],[9],[0,1,2],[4,-2,9]]:
    saved=list(values)
    assert solution.valid_order(values,ascending) is True
    assert solution.valid_order(values,descending) is True
    assert values==saved
assert solution.valid_order([0,1,2],cyclic) is False
assert solution.valid_order([0,1],lambda x,y:0) is False
assert solution.valid_order([0,1],lambda x,y:0 if x==y else -1) is False
assert solution.valid_order([0],lambda x,y:1) is False

print('REGRESSION_PASS')
