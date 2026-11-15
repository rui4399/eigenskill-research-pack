import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for text in ['', 'ok', '找不到资源']:
    for failed in (False,True):
        assert solution.result(text,failed)=={'content':[{'type':'text','text':text}],'isError':failed}

print('REGRESSION_PASS')
