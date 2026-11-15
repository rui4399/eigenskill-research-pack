import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for coeffs in [[],[0],[3],[1,2,3],[2,-1,0,4]]:
    saved=list(coeffs)
    def correct(x):return sum(c*x**i for i,c in enumerate(coeffs))
    assert solution.valid(coeffs,correct) is True
    for broken_at in range(-2,3):
        def broken(x):return correct(x)+(x==broken_at)
        assert solution.valid(coeffs,broken) is False
    assert coeffs==saved

print('REGRESSION_PASS')
