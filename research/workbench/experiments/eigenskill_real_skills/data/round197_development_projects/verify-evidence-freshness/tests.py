import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for now,age,r,want in [(100,10,{'status':'passed','checked_at':90},True),(100,10,{'status':'passed','checked_at':100},True),(100,10,{'status':'passed','checked_at':89},False),(100,10,{'status':'passed','checked_at':101},False),(0,0,{'status':'passed','checked_at':0},True),(1,1,{'status':'passed','checked_at':True},False),(100,10,{'status':'pending','checked_at':99},False),(100,10,{'status':'passed'},False),(100,10,None,False)]:
    before=dict(r) if isinstance(r,dict) else r
    assert solution.fresh(now,age,r) is want
    assert r==before

print('REGRESSION_PASS')
