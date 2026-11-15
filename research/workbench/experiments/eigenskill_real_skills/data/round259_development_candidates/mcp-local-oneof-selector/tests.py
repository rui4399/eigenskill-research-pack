import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
missing=object()
values=[missing,None,False,True,0,1,'','x',' ',[],{}]
for p,u in product(values,repeat=2):
    args={'extra':'allowed'}
    if p is not missing: args['path']=p
    if u is not missing: args['uri']=u
    saved=dict(args)
    present=[v for v in [p,u] if v is not missing]
    want=len(present)==1 and isinstance(present[0],str) and present[0]!=''
    assert solution.selector_ok(args) is want and args==saved

print('REGRESSION_PASS')
