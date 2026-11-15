import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for args in [{'query':'a'}, {'query':'雪','limit':1}, {'query':'a','limit':100}]:
    assert solution.valid_args(args) is True
for args in [None, [], {}, {'query':''}, {'query':1}, {'query':'a','limit':True}, {'query':'a','limit':0}, {'query':'a','limit':101}, {'query':'a','limit':1.0}, {'query':'a','extra':1}]:
    assert solution.valid_args(args) is False, args

print('REGRESSION_PASS')
