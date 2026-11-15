"""Materialize disposable Python repair projects and execute real regression tests.

This is a trusted-development harness, NOT an OS security sandbox for untrusted code.
No model inference is performed by this file.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    'tenant-cache': dict(
        task='Repair cross-tenant cache contamination. Preserve cache reuse for repeated requests within a tenant. Edit solution.py, then run python -I tests.py.',
        buggy='def cache_key(tenant, resource):\n    return resource\n',
        gold='def cache_key(tenant, resource):\n    return (tenant, resource)\n',
        mutant='def cache_key(tenant, resource):\n    return (tenant, resource, object())\n',
        tests='''cache = {}; calls = []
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
'''),
    'retry-budget': dict(
        task='Repair retry accounting. max_attempts includes the first call. Return the first successful result; raise the last error when attempts are exhausted. Edit solution.py and run python -I tests.py.',
        buggy='def retry(operation, max_attempts):\n    for i in range(max_attempts + 1):\n        try:\n            return operation()\n        except RuntimeError:\n            if i == max_attempts:\n                raise\n',
        gold='def retry(operation, max_attempts):\n    for i in range(max_attempts):\n        try:\n            return operation()\n        except RuntimeError:\n            if i == max_attempts - 1:\n                raise\n',
        mutant='def retry(operation, max_attempts):\n    return operation()\n',
        tests='''for budget in (1, 2, 4):
    calls = []
    def fail():
        calls.append(1)
        raise RuntimeError('transient')
    try:
        solution.retry(fail, budget)
        raise AssertionError('must propagate failure')
    except RuntimeError:
        pass
    assert len(calls) == budget
calls = []
def recover():
    calls.append(1)
    if len(calls) < 2:
        raise RuntimeError('transient')
    return 42
assert solution.retry(recover, 3) == 42
assert len(calls) == 2
'''),
    'page-offset': dict(
        task='Repair one-based page slicing. page=1 is the first page. Preserve order and return only the requested page, including partial or empty final pages. Edit solution.py and run python -I tests.py.',
        buggy='def page(items, number, size):\n    return items[number * size:(number + 1) * size]\n',
        gold='def page(items, number, size):\n    return items[(number - 1) * size:number * size]\n',
        mutant='def page(items, number, size):\n    return items[:size]\n',
        tests='''items = list(range(11))
assert solution.page(items, 1, 4) == [0,1,2,3]
assert solution.page(items, 2, 4) == [4,5,6,7]
assert solution.page(items, 3, 4) == [8,9,10]
assert solution.page(items, 4, 4) == []
assert solution.page([], 1, 4) == []
assert solution.page(items, 2, 1) == [1]
'''),
    'money-rounding': dict(
        task='Convert decimal price strings to integer cents using decimal ROUND_HALF_UP, including refunds. Avoid binary floating-point rounding. Edit solution.py and run python -I tests.py.',
        buggy='def cents(price):\n    return round(float(price) * 100)\n',
        gold='from decimal import Decimal, ROUND_HALF_UP\ndef cents(price):\n    return int((Decimal(price) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))\n',
        mutant='def cents(price):\n    return int(float(price) * 100 + 0.5)\n',
        tests='''expected = {'1.005':101, '2.675':268, '-1.005':-101, '0':0, '12.34':1234, '-2.675':-268}
for value, result in expected.items():
    assert solution.cents(value) == result, (value, solution.cents(value), result)
'''),
}

def test_source(case):
    # Isolated interpreter ignores cwd import paths; explicitly load only project solution.
    return '''import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('solution', Path(__file__).with_name('solution.py'))
solution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solution)
''' + case['tests'] + "\nprint('REGRESSION_PASS')\n"

def execute(project):
    completed = subprocess.run([sys.executable, '-I', str(project/'tests.py')],
        cwd=project, capture_output=True, text=True, timeout=10)
    return dict(exit_code=completed.returncode, stdout=completed.stdout, stderr=completed.stderr,
        solution_sha256=hashlib.sha256((project/'solution.py').read_bytes()).hexdigest(),
        tests_sha256=hashlib.sha256((project/'tests.py').read_bytes()).hexdigest())

def main():
    destination = ROOT/'data'/'round171_real_projects'
    destination.mkdir(exist_ok=True)
    traces=[]
    for name, case in CASES.items():
        project=destination/name
        project.mkdir(exist_ok=True)
        files={'solution.py':case['buggy'], 'tests.py':test_source(case), 'TASK.md':case['task']+'\n'}
        for filename, content in files.items():
            path=project/filename
            if path.exists() and path.read_text()!=content:
                raise RuntimeError(f'refuse overwrite modified fixture: {path}')
            path.write_text(content)
        # All grading trials run in separate temporary project directories.
        for variant in ('buggy','gold','mutant'):
            with tempfile.TemporaryDirectory(prefix='eigenskill-r171-') as temp:
                trial=Path(temp)
                (trial/'solution.py').write_text(case[variant])
                (trial/'tests.py').write_text(test_source(case))
                result=execute(trial)
            assert (result['exit_code']==0)==(variant=='gold'), (name,variant,result)
            traces.append(dict(task=name,variant=variant,**result))
    report=dict(scope='real Python subprocess regression harness; hand-authored trials, no model inference',
        model_generations=0, runnable_development_projects=len(CASES), independent_reviewed_scenes=0,
        relations_reviewed=0, security='trusted development only; -I is not an OS sandbox',
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),trials=traces)
    output=ROOT/'outputs'/'round171_real_project_validation.json'
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='trials'}))

if __name__=='__main__':
    main()
