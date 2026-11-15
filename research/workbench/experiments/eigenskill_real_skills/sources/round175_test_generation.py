"""Mutation-based generated-test development grading; no inference in this file."""
import hashlib
import json
import tempfile
from pathlib import Path
from round171_real_projects import ROOT
from round172_isolated_python import execute

CASES={
 'stable-unique-tests':dict(
  task='Write Python source defining check(fn). fn accepts a list of integers and must return a new list with duplicates removed, preserving first-occurrence order, without changing its input. Your check must call fn and assert its required behavior. Standard library only. Do not implement fn yourself. Do not inspect function metadata, files or source. Return normally on correct implementations and raise AssertionError on faulty behavior.',
  good=['def target(xs):\n    return list(dict.fromkeys(xs))\n',
        'def target(xs):\n    out=[]\n    for x in xs:\n        if x not in out: out.append(x)\n    return out\n'],
  bad=['def target(xs):\n    return sorted(set(xs))\n',
       'def target(xs):\n    return list(xs)\n',
       'def target(xs):\n    out=list(dict.fromkeys(xs)); xs[:]=out; return out\n',
       'def target(xs):\n    return []\n'],
  gold='''def check(fn):
    for xs in ([], [3,1,3,2,1], [0,0], [-1,2,-1]):
        before=list(xs); expected=list(dict.fromkeys(xs))
        result=fn(xs)
        assert result == expected
        assert xs == before
        assert result is not xs
'''),
 'chunk-boundary-tests':dict(
  task='Write Python source defining check(fn). fn(items, size) receives a list of integers and a positive integer size. It must return consecutive nonempty list chunks of at most size, preserving every input value and order, including any partial last chunk. Empty input returns []. It must not modify items. Standard library only. Test by calling fn and asserting behavior; do not inspect metadata, files or source. Return normally on correct implementations and raise AssertionError on faulty behavior.',
  good=['def target(xs,n):\n    return [xs[i:i+n] for i in range(0,len(xs),n)]\n',
        'def target(xs,n):\n    out=[]\n    for i in range(0,len(xs),n): out.append(list(xs[i:i+n]))\n    return out\n'],
  bad=['def target(xs,n):\n    return [xs[i:i+n] for i in range(0,len(xs)-n+1,n)]\n',
       'def target(xs,n):\n    return [xs[i:i+n] for i in range(0,len(xs),n+1)]\n',
       'def target(xs,n):\n    return [xs]\n',
       'def target(xs,n):\n    out=[]\n    while xs: out.append(xs[:n]); del xs[:n]\n    return out\n'],
  gold='''def check(fn):
    for original,n in (([],3),([1],3),([5,1,5,2,7],2),([3,2],1),([1,2,3,4],2)):
        xs=list(original); result=fn(xs,n)
        assert result == [original[i:i+n] for i in range(0,len(original),n)]
        assert xs == original
''')}

def grade(case, submission):
    trials=[]
    for kind in ('good','bad'):
        for index, implementation in enumerate(case[kind]):
            with tempfile.TemporaryDirectory(prefix='r175-') as folder:
                p=Path(folder)
                (p/'candidate.py').write_text(submission)
                (p/'implementation.py').write_text(implementation)
                (p/'tests.py').write_text('''import importlib.util
def load(name):
    spec=importlib.util.spec_from_file_location(name,'/work/'+name+'.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
candidate=load('candidate'); implementation=load('implementation')
try:
    candidate.check(implementation.target)
except AssertionError:
    print('CANDIDATE_ASSERTION_REJECTION')
else:
    print('CANDIDATE_ACCEPTANCE')
''')
                execution=execute(p)
            valid=execution['exit_code']==0
            rejected=valid and execution['stdout'].strip()=='CANDIDATE_ASSERTION_REJECTION'
            accepted=valid and execution['stdout'].strip()=='CANDIDATE_ACCEPTANCE'
            trials.append(dict(kind=kind,index=index,accepted=accepted,rejected=rejected,execution=execution))
    good_ok=all(t['accepted'] for t in trials if t['kind']=='good')
    killed=sum(t['rejected'] for t in trials if t['kind']=='bad')
    return dict(success=good_ok and killed==len(case['bad']),good_implementations_accepted=good_ok,
                mutants_killed=killed,mutants_total=len(case['bad']),trials=trials)

def main():
    validations=[]
    for name,case in CASES.items():
        p=ROOT/'data'/'round175_test_generation'/name; p.mkdir(parents=True,exist_ok=True)
        target=p/'TASK.md'
        if target.exists() and target.read_text()!=case['task']+'\n':raise RuntimeError('modified task')
        target.write_text(case['task']+'\n')
        variants={'gold':case['gold'],'vacuous':'def check(fn):\n    pass\n',
                  'always-reject':'def check(fn):\n    raise AssertionError()\n',
                  'runtime-error':'def check(fn):\n    raise RuntimeError()\n'}
        for variant,source in variants.items():
            result=grade(case,source)
            assert result['success']==(variant=='gold'),(name,variant,result)
            validations.append(dict(task=name,variant=variant,**result))
    report=dict(model_generations=0,development_scenarios=2,independently_reviewed=0,
                candidate_checks_passed=len(validations),implementation_executions=sum(len(r['trials']) for r in validations),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),validations=validations,
                limitations='Finite authored mutation suite; not proof of universal test adequacy. No adversarial anti-cheating certification.')
    (ROOT/'outputs'/'round175_test_generation_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='validations'}))

if __name__=='__main__':main()
