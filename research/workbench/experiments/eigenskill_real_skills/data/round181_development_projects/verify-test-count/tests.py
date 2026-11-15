import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
assert solution.sufficient({'exit_code':0,'collected':3,'passed':3}) is True
for r in [{},{'exit_code':0},{'exit_code':0,'collected':0,'passed':0},{'exit_code':1,'collected':3,'passed':3},{'exit_code':0,'collected':3,'passed':2},{'exit_code':False,'collected':1,'passed':1},{'exit_code':0,'collected':True,'passed':1},{'exit_code':0,'collected':1,'passed':True}]:
    assert solution.sufficient(r) is False,r

print('REGRESSION_PASS')
