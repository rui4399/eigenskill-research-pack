import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for r,w in [({"content":[]},[]),({"content":[{"type":"text","text":"b"},{"type":"image","data":"x"},{"type":"text","text":""},{"type":"text","text":"b"}]},["b","","b"])]:
    before=repr(r)
    assert solution.text_blocks(r)==w and repr(r)==before
for r in [None,{}, {"content":{}},{"content":[None]},{"content":[{"type":"text"}]},{"content":[{"type":"text","text":3}]}]:
    try:
        solution.text_blocks(r)
    except ValueError:
        pass
    else:
        assert False,"must reject malformed input"

print('REGRESSION_PASS')
