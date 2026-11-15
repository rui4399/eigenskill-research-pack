import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
msg={'jsonrpc':'2.0','method':'tools/list'}; before=dict(msg)
assert solution.reply(msg,[]) is None
assert msg==before
for ident in [0,None,1,'request-1']:
    msg={'jsonrpc':'2.0','method':'tools/list','id':ident};before=dict(msg)
    result={'tools':[]}
    assert solution.reply(msg,result)=={'jsonrpc':'2.0','id':ident,'result':result}
    assert msg==before

print('REGRESSION_PASS')
