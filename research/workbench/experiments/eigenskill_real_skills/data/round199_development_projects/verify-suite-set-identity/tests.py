import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for e,r,w in [(set(),[],True),({'a'},[('a','passed')],True),({'a','b'},[('a','passed'),('a','passed')],False),({'a'},[('a','failed'),('a','passed')],False),({'a'},[('a','passed'),('a','pending')],False),({'a'},[('z','failed'),('a','passed')],True),({'a'},[],False)]:
    assert solution.complete(e,r) is w

print('REGRESSION_PASS')
