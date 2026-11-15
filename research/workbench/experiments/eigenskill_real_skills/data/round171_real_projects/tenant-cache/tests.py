import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
cache = {}; calls = []
def fetch(tenant, resource):
    key = solution.cache_key(tenant, resource)
    if key not in cache:
        calls.append((tenant, resource))
        cache[key] = tenant + ':' + resource
    return cache[key]
assert fetch('alpha', 'invoice') == 'alpha:invoice'
assert fetch('beta', 'invoice') == 'beta:invoice'
assert fetch('alpha', 'invoice') == 'alpha:invoice'
assert fetch('alpha', 'profile') == 'alpha:profile'
assert fetch('beta', 'invoice') == 'beta:invoice'
assert len(calls) == 3, 'cache reuse is required'

print('REGRESSION_PASS')
