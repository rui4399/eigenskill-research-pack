import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for last,e,w in [(0,[],False),(0,[("r",0,"done")],True),(1,[("r",1,"done")],False),(1,[("r",1,"done"),("r",0,"ok")],True),(1,[("r",0,"ok"),("r",1,"done"),("r",0,"ok")],False),(1,[("r",0,"fail"),("r",1,"done")],False),(0,[("r",0,"done"),("x",9,"fail")],True),(0,[("r",0,"done"),("r",1,"ok")],False)]:
    assert solution.complete("r",last,e) is w

print('REGRESSION_PASS')
