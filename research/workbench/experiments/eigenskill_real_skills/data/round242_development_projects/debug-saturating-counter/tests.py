import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
for limit in range(4):
    for start in range(limit+1):
        for n in range(4):
            for seq in product(range(-4,5),repeat=n):
                ds=list(seq); saved=list(ds); expected=start
                for d in ds:
                    expected+=d
                    if expected<0: expected=0
                    if expected>limit: expected=limit
                assert solution.counter(start,ds,limit)==expected
                assert ds==saved

print('REGRESSION_PASS')
