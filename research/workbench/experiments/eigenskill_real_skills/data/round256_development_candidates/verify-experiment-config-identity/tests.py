import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import product
keys=['model','dataset','seed','precision','scoring','']
required={k:'expected:'+k for k in keys}
for states in product([0,1,2],repeat=len(keys)):
    observed={k:('expected:'+k if state==1 else 'different') for k,state in zip(keys,states) if state}
    observed['extra']='allowed'; saved=(dict(required),dict(observed))
    assert solution.certified(required,observed) is all(s==1 for s in states)
    assert (required,observed)==saved
assert solution.certified({}, {'extra':'x'}) is True
assert solution.certified({'':'v'},{'':'v','extra':'x'}) is True

print('REGRESSION_PASS')
