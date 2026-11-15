import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for events,want in [([],[]),([("subscribe","a")],[]),([("initialize",""),("subscribe","b"),("subscribe","a"),("subscribe","a")],["a","b"]),([("initialize",""),("subscribe","a"),("initialize","")],[]),([("initialize",""),("subscribe","a"),("close",""),("subscribe","b")],[]),([("initialize",""),("unsubscribe","a"),("subscribe","b"),("unsubscribe","b")],[])]:
    before=list(events)
    assert solution.subscriptions(events)==want and events==before

print('REGRESSION_PASS')
