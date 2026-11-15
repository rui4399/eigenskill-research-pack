import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for r in range(-5,6):
    for limit in range(-6,7):
        samples=[r-1+k/8 for k in range(16)]
        expected=all(x<=limit for x in samples)
        assert solution.certified(r,limit) is expected

print('REGRESSION_PASS')
