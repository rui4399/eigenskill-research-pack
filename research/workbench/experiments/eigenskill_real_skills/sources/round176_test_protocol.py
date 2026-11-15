"""Versioned retrospective diagnostic; never replaces R175 primary scores."""
import ast,json,re,tempfile,hashlib
from pathlib import Path
from round175_test_generation import ROOT,CASES
from round172_isolated_python import execute

def extract(raw):
    match=re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*',raw,re.S)
    source=match.group(1) if match else raw
    tree=ast.parse(source)
    forbidden={'open','eval','exec','compile','getattr','setattr','globals','locals','vars','dir','__import__','input','help','breakpoint'}
    safe_modules={'math','itertools','collections','functools','random','statistics'}
    for node in ast.walk(tree):
        if isinstance(node,ast.Import) and any(n.name not in safe_modules for n in node.names):raise ValueError('import not allowed')
        if isinstance(node,ast.ImportFrom) and (node.level or node.module not in safe_modules):raise ValueError('import not allowed')
        if isinstance(node,ast.Attribute) and node.attr.startswith('_'):raise ValueError('private attribute not allowed')
        if isinstance(node,ast.Name) and (node.id in forbidden or node.id.startswith('__')):raise ValueError('name not allowed')
    return source

def grade(case,source):
    trials=[]
    harness='''import contextlib,io,importlib.util,json
def load(name):
    spec=importlib.util.spec_from_file_location(name,'/work/'+name+'.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
calls=0
def wrapped(*args,**kwargs):
    global calls
    calls+=1
    return implementation.target(*args,**kwargs)
status='error'; captured=io.StringIO()
try:
    with contextlib.redirect_stdout(captured),contextlib.redirect_stderr(captured):
        candidate=load('candidate');implementation=load('implementation')
        try: candidate.check(wrapped)
        except AssertionError: status='reject'
        else: status='accept'
except BaseException as exc: status='error:'+type(exc).__name__
print(json.dumps(dict(status=status,calls=calls,captured=captured.getvalue()[:4096])))
'''
    for kind in ('good','bad'):
        for index,implementation in enumerate(case[kind]):
            with tempfile.TemporaryDirectory(prefix='r176-') as folder:
                p=Path(folder)
                for file,text in [('candidate.py',source),('implementation.py',implementation),('tests.py',harness)]: (p/file).write_text(text)
                result=execute(p)
            detail=None
            if result['exit_code']==0:
                try:detail=json.loads(result['stdout'])
                except (ValueError,TypeError):pass
            trials.append(dict(kind=kind,index=index,execution=result,detail=detail))
    good_ok=all(t['detail'] and t['detail']['status']=='accept' and t['detail']['calls']>0 for t in trials if t['kind']=='good')
    killed=sum(bool(t['detail'] and t['detail']['status']=='reject' and t['detail']['calls']>0) for t in trials if t['kind']=='bad')
    return dict(success=bool(good_ok and killed==len(case['bad'])),good_accepted_and_called=bool(good_ok),mutants_killed=killed,trials=trials)

def main():
    checks=[]
    for name,case in CASES.items():
        for variant,source in {'gold':case['gold'], 'printing-gold':case['gold']+'\nprint("display only")\n','empty':'def check(fn):\n    pass\n','reject':'def check(fn):\n    assert False\n','error':'def check(fn):\n    raise RuntimeError()\n'}.items():
            result=grade(case,extract(source));assert result['success']==(variant in ('gold','printing-gold'))
            checks.append(dict(task=name,variant=variant,**result))
    rows=[]
    for row in map(json.loads,(ROOT/'outputs/round175_qwen25_test_generation.jsonl').read_text().splitlines()):
        try:result=grade(CASES[row['task']],extract(row['raw_output']));error=None
        except (ValueError,SyntaxError) as exc:result=None;error=str(exc)
        rows.append(dict(task=row['task'],condition=row['condition'],original_success=row['success'],diagnostic=result,error=error))
    output=dict(model_generations=0,retrospective=True,validation_checks=checks,records=rows,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),limitations='post-hoc development diagnostic; not independent efficacy evidence; call counting is not anti-cheating certification; inherited namespace limitations')
    (ROOT/'outputs/round176_relaxed_protocol_diagnostic.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(dict(checks=len(checks),records=len(rows),successes=sum(bool(r['diagnostic'] and r['diagnostic']['success']) for r in rows),summary=[dict(task=r['task'],condition=r['condition'],good= r['diagnostic']['good_accepted_and_called'] if r['diagnostic'] else None,killed=r['diagnostic']['mutants_killed'] if r['diagnostic'] else None,calls=[t['detail']['calls'] if t['detail'] else None for t in r['diagnostic']['trials']] if r['diagnostic'] else None) for r in rows])))

if __name__=='__main__':main()
