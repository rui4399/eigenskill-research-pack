import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for bits in range(1,9):
    for value in range(1<<bits):
        got=solution.signed(value,bits)
        assert -(1<<(bits-1)) <= got < (1<<(bits-1))
        assert got % (1<<bits)==value

print('REGRESSION_PASS')
