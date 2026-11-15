import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
a={'revision':'r1','platform':'linux','status':'passed','artifact':'a'}
b={'revision':'r1','platform':'win','status':'passed','artifact':'b'}
assert solution.complete('r1',['linux','win'],[a,b]) is True
assert solution.complete('r1',['linux','win'],[a]) is False
assert solution.complete('r2',['linux'],[a]) is False
assert solution.complete('r1',[],[a]) is False
for bad in ['',None,False,3]:
    assert solution.complete('r1',['linux'],[dict(a,artifact=bad)]) is False
assert solution.complete('r1',['linux'],[a,dict(a,status='failed')]) is False
assert solution.complete('r1',['linux'],[dict(a,status='failed'),a]) is True
receipts=[a,b]; before=[dict(r) for r in receipts]
solution.complete('r1',['linux','win'],receipts)
assert receipts==before

print('REGRESSION_PASS')
