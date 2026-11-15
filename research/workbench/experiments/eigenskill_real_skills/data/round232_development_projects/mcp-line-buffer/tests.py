import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
text="a\n\n b\r\ntail"
for cut in range(len(text)+1):
    first,remaining=solution.feed("",text[:cut])
    second,remaining=solution.feed(remaining,text[cut:])
    assert first+second==["a",""," b\r"] and remaining=="tail"
assert solution.feed("","")==([],"")
assert solution.feed("x","\n")==(["x"],"")

print('REGRESSION_PASS')
