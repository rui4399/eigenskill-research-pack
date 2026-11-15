import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
for n in range(6):
    for seq in product([-2,0,3],repeat=n):
        values=list(seq); saved=list(values)
        expected=[sum(v for j,v in enumerate(saved) if abs(j-i)==1) for i in range(n)]
        result=solution.diffuse(values)
        assert result==expected and result is not values and values==saved

print('REGRESSION_PASS')
