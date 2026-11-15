import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
import json
for p in [{},{'z':1,'a':2},{'message':'完成','values':[1,True,None]}]:
    before=json.dumps(p)
    got=solution.envelope(p)
    assert got=={'structuredContent':p,'content':[{'type':'text','text':json.dumps(p,ensure_ascii=False,sort_keys=True)}]}
    assert json.loads(got['content'][0]['text'])==got['structuredContent']
    assert json.dumps(p)==before

print('REGRESSION_PASS')
