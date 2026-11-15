import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import permutations
entries=[(0,None),('0',False),(1,0),('1','ok')]
for seq in permutations(entries):
    for request in [0,'0',1,'1',2,'2','']:
        pending=list(seq); saved=list(pending)
        kept=[]; removed=[]
        for i,p in saved:
            if type(i) is type(request) and i==request: removed.append(p)
            else: kept.append((i,p))
        result=solution.cancel(pending,request)
        assert result==(kept,removed)
        assert pending==saved and result[0] is not pending
        assert type(result[0]) is list and type(result[1]) is list
assert solution.cancel([],0)==([],[])

print('REGRESSION_PASS')
