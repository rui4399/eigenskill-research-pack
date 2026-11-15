import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
slash=chr(92)
for fields in [[''],['',''],['a','b'],['a|b',''],[slash,'x'],['|',slash+'|','end'+slash],['雪','|雪']]:
    before=list(fields)
    encoded=solution.encode(fields)
    expected='|'.join(''.join(slash+c if c in (slash,'|') else c for c in v) for v in fields)
    assert encoded==expected
    assert solution.decode(encoded)==fields
    assert solution.encode(solution.decode(encoded))==encoded
    assert fields==before

print('REGRESSION_PASS')
