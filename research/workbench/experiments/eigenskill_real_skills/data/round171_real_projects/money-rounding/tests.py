import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
expected = {'1.005':101, '2.675':268, '-1.005':-101, '0':0, '12.34':1234, '-2.675':-268}
for value, result in expected.items():
    assert solution.cents(value) == result, (value, solution.cents(value), result)

print('REGRESSION_PASS')
