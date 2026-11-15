import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
from itertools import combinations_with_replacement
for n in range(5):
    for seq in combinations_with_replacement(range(-2,3),n):
        values=list(seq); saved=list(values)
        for target in range(-3,4):
            expected_index=sum(x<target for x in values)
            for index in range(-1,n+2):
                assert solution.valid_index(values,target,index) is (index==expected_index)
                assert values==saved

print('REGRESSION_PASS')
