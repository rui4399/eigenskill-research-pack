import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
edges=[("b","c"),("a","b"),("c","g"),("g","a"),("d","e")]
saved=list(edges)
for a in ["a","b","c","g","d","e","z"]:
    for b in ["a","b","c","g","d","e","z"]:
        expected=a==b or ({a,b}<={"a","b","c","g"}) or ({a,b}<={"d","e"})
        assert solution.connected(edges,a,b) is expected
assert solution.connected([],"z","z") is True
assert solution.connected([],"z","q") is False
assert edges==saved

print('REGRESSION_PASS')
