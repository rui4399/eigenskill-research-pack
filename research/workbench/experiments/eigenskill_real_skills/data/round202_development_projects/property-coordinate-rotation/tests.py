import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for p in [(2,3),(0,0),(-4,1)]:
    for k in range(-9,10):
        want=[p,(-p[1],p[0]),(-p[0],-p[1]),(p[1],-p[0])][k%4]
        assert solution.rotate(p,k)==want
        assert type(solution.rotate(p,k)) is tuple
        assert solution.rotate(solution.rotate(p,k),-k)==p

print('REGRESSION_PASS')
