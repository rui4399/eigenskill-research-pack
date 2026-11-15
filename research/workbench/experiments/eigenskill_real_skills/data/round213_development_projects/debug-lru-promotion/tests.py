import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for xs,k,c,w in [([],"a",2,["a"]),(["a","b"],"a",2,["b","a"]),(["a","b"],"c",2,["b","c"]),(["a"],"a",1,["a"]),(["a"],"b",3,["a","b"])]:
    before=list(xs)
    assert solution.touch(xs,k,c)==w and xs==before

print('REGRESSION_PASS')
