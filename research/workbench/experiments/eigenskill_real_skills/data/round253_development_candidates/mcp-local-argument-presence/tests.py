import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
import json
for present in [False,True]:
    for value in [None,False,0,"",[],{},3,"ok"]:
        for default in [None,9,"fallback"]:
            for nullable in [False,True]:
                args={"other":7}
                if present: args["x"]=value
                saved=json.dumps(args,sort_keys=True)
                expected=(True,default) if not present else ((nullable,None) if value is None else (True,value))
                result=solution.resolve(args,"x",default,nullable)
                assert result==expected
                assert type(result[0]) is bool
                assert json.dumps(args,sort_keys=True)==saved

print('REGRESSION_PASS')
