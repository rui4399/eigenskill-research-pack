import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
c={"a":["find","find","only"],"b":["find"],"":["empty","find"]}; before={k:list(v) for k,v in c.items()}
for s,n,w in [(None,"find",None),(None,"only",("a","only")),(None,"absent",None),("b","find",("b","find")),("b","only",None),("missing","find",None),("","find",("","find")),("","empty",("","empty"))]:
    assert solution.resolve(c,s,n)==w and c==before

print('REGRESSION_PASS')
