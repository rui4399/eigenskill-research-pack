import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for p in [[],[0],[1,0],[1,2,0],[2,0,3,1]]:
    before=list(p)
    q=solution.inverse(p)
    assert len(q)==len(p) and p==before
    assert all(q[p[i]]==i and p[q[i]]==i for i in range(len(p)))
    assert solution.inverse(q)==p

print('REGRESSION_PASS')
