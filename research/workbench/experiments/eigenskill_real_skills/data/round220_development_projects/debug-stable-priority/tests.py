import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for jobs,want in [([],[]),([(2,"a"),(2,"z"),(3,"b"),(2,"a")],["b","a","z","a"]),([(-2,"x"),(0,"y"),(-2,"w")],["y","x","w"]),([(1,"z"),(1,"a")],["z","a"])]:
    before=list(jobs)
    assert solution.schedule(jobs)==want and jobs==before

print('REGRESSION_PASS')
