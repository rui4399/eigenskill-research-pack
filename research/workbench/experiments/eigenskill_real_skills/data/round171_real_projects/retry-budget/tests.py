import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for budget in (1, 2, 4):
    calls = []
    def fail():
        calls.append(1)
        raise RuntimeError('transient')
    try:
        solution.retry(fail, budget)
        raise AssertionError('must propagate failure')
    except RuntimeError:
        pass
    assert len(calls) == budget
calls = []
def recover():
    calls.append(1)
    if len(calls) < 2:
        raise RuntimeError('transient')
    return 42
assert solution.retry(recover, 3) == 42
assert len(calls) == 2

print('REGRESSION_PASS')
