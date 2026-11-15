import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from fractions import Fraction
for n in list(range(-101,102))+[10**400+1,-10**400-1]:
    for d in range(1,18):
        assert solution.rounded_ratio(n,d)==round(Fraction(n,d))
        assert type(solution.rounded_ratio(n,d)) is int

print('REGRESSION_PASS')
