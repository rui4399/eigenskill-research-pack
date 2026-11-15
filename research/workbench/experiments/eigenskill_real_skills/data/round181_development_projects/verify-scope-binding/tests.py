import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.covered('prod',[],[]) is True
assert solution.covered('prod',['unit'],[{'environment':'dev','check':'unit','passed':True}]) is False
assert solution.covered('prod',['unit','smoke'],[{'environment':'prod','check':'unit','passed':True}]) is False
e=[{'environment':'prod','check':'unit','passed':True},{'environment':'prod','check':'smoke','passed':True}]
assert solution.covered('prod',['unit','smoke'],e) is True
assert solution.covered('prod',['unit'],[{'environment':'prod','check':'unit','passed':False}]) is False

print('REGRESSION_PASS')
