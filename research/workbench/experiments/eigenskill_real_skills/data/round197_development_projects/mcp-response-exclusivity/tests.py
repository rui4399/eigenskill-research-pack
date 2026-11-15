import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
base={'jsonrpc':'2.0','id':None}
cases=[(dict(base,result=None),True),(dict(base,result=0,extra=1),True),(dict(base,error={'code':-1,'message':'bad'}),True),(dict(base,result=None,error={'code':-1,'message':'bad'}),False),(base,False),({'jsonrpc':'2.0','result':1},False),(dict(base,error={'code':True,'message':'bad'}),False),(dict(base,error={'code':1}),False),(dict(base,error=None),False),(dict(base,jsonrpc='1.0',result=1),False),(None,False)]
for value,want in cases:
    before=repr(value)
    assert solution.valid_response(value) is want
    assert repr(value)==before

print('REGRESSION_PASS')
