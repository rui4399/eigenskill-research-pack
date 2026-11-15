import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
for batch in [[],[{"method":"note"}],[{"method":"a","id":0},{"method":"note"},{"method":"b","id":""},{"method":"c","id":None},{"method":"d","id":7}]]:
    before=[dict(x) for x in batch]
    want=[{"jsonrpc":"2.0","id":x["id"],"result":x["method"]} for x in batch if "id" in x]
    assert solution.responses(batch)==want and batch==before

print('REGRESSION_PASS')
