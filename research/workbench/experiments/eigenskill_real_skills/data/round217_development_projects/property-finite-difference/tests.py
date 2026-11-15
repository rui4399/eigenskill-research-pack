import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for xs in [[0],[1,4,2,-3],[-2,-2,5],[7,6,5,4]]:
    before=list(xs); ds=solution.differences(xs); saved=list(ds)
    assert ds==[xs[i+1]-xs[i] for i in range(len(xs)-1)]
    assert solution.restore(xs[0],ds)==xs and xs==before and ds==saved
assert solution.restore(3,[])==[3]

print('REGRESSION_PASS')
