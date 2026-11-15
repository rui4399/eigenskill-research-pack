import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
import json
for items, cursor in [([],None), ([{'name':'雪','enabled':True}], 'page-2'), ([1,None], '')]:
    result=solution.tool_result(items,cursor)
    assert result['isError'] is False
    assert isinstance(result['content'],list) and len(result['content']) == 1
    block=result['content'][0]; assert block['type'] == 'text' and isinstance(block['text'],str)
    assert json.loads(block['text']) == {'items':items,'next_cursor':cursor}

print('REGRESSION_PASS')
