"""Reference and rejection checks for the R271 edit_file contract; no model calls."""
import json
import tempfile
from pathlib import Path
from round271_workflow_engine import Workflow,digest,verified_workflow_completion

ROOT=Path(__file__).resolve().parents[1]
OPS={'read_file','run_public_tests','run_candidate_tests','edit_file','submit'}

def expect_rejection(workflow,**args):
    before={name:(workflow.work/name).read_bytes() if (workflow.work/name).exists() else None for name in workflow.writable}
    revision=workflow.revision
    try:workflow.call('edit_file',**args)
    except (AssertionError,ValueError,KeyError,TypeError):pass
    else:raise AssertionError('invalid edit accepted')
    assert workflow.revision==revision
    assert before=={name:(workflow.work/name).read_bytes() if (workflow.work/name).exists() else None for name in workflow.writable}
    assert not list(workflow.work.glob('.r271-edit-*'))

def main():
    checks=[]
    with tempfile.TemporaryDirectory(prefix='r271-edit-check-') as temp:
        root=Path(temp);fixture=root/'fixture';fixture.mkdir()
        (fixture/'TASK.md').write_text('Repair value, then rerun public tests.')
        (fixture/'solution.py').write_text('def value(x):\n    return x-1\n')
        test='import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n'
        (fixture/'public_tests.py').write_text(test)
        hidden=root/'hidden.py';hidden.write_text(test+'assert solution.value(0)==1\n')
        def flow(domain='debugging',writable=None):
            return Workflow(fixture,hidden,['TASK.md','solution.py'],writable or ['solution.py'],domain=domain,allowed_ops=OPS)

        w=flow()
        try:
            assert w.call('read_file',path='TASK.md')['bytes']>0
            assert w.call('run_public_tests')['exit_code']!=0
            source=w.call('read_file',path='solution.py')['sha256']
            assert w.call('read_file',path='solution.py')['revision']==0
            expect_rejection(w,path='solution.py',mode='replace',expected_sha256='0'*64,old='x-1',new='x+1')
            changed=w.call('edit_file',path='solution.py',mode='replace',expected_sha256=source,old='x-1',new='x+1')
            assert changed['before_sha256']==source and changed['after_sha256']==digest((w.work/'solution.py').read_bytes())
            assert w.call('run_public_tests')['exit_code']==0
            score=w.call('submit')
            assert score['hidden_pass'] and verified_workflow_completion('debugging',score,w.log)
            checks.append('replace_and_full_reference_flow')
        finally:w.close()

        w=flow()
        try:
            source=w.call('read_file',path='solution.py')['sha256']
            expect_rejection(w,path='solution.py',mode='replace',expected_revision=1,old='x-1',new='x+1')
            expect_rejection(w,path='solution.py',mode='replace',expected_sha256=source,old='missing',new='x+1')
            expect_rejection(w,path='solution.py',mode='replace',expected_sha256=source,old=' ',new='  ')
            expect_rejection(w,path='solution.py',mode='create',expected_sha256=None,content='x')
            expect_rejection(w,path='../hidden.py',mode='create',expected_sha256=None,content='x')
            expect_rejection(w,path='solution.py',mode='patch',expected_sha256=source,edits=[{'old':'x-1','new':'x+1'},{'old':'x-1','new':'x+2'}])
            patch=w.call('edit_file',path='solution.py',mode='patch',expected_sha256=source,edits=[{'old':'def value(x):','new':'def value(x: int) -> int:'},{'old':'x-1','new':'x+1'}])
            assert patch['mode']=='patch' and patch['revision']==1
            expect_rejection(w,path='solution.py',mode='replace',expected_sha256=source,old='x+1',new='x+2')
            expect_rejection(w,path='solution.py',mode='replace',expected_revision=0,old='x+1',new='x+2')
            assert w.call('submit')['hidden_pass']
            checks.append('patch_atomicity_stale_hash_and_path_rejections')
        finally:w.close()

        tdd=flow('tdd',['solution.py','candidate_tests.py'])
        try:
            expect_rejection(tdd,path='candidate_tests.py',mode='create',expected_sha256='0'*64,content='assert True')
            created=tdd.call('edit_file',path='candidate_tests.py',mode='create',expected_sha256=None,
                content='import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n')
            assert created['before_sha256'] is None
            expect_rejection(tdd,path='candidate_tests.py',mode='create',expected_sha256=None,content='assert False')
            assert tdd.call('run_candidate_tests')['exit_code']!=0
            current=tdd.call('read_file',path='solution.py')['sha256']
            tdd.call('edit_file',path='solution.py',mode='replace',expected_sha256=current,old='x-1',new='x+1')
            assert tdd.call('run_candidate_tests')['exit_code']==0
            score=tdd.call('submit')
            assert score['hidden_pass'] and verified_workflow_completion('tdd',score,tdd.log)
            checks.append('tdd_create_red_green_hidden')
        finally:tdd.close()
    report=dict(model_generations=0,checks=checks,passed=len(checks),scope='Artificial old-style engineering fixture only')
    output=ROOT/'outputs/round271_edit_interface_check_v2.json'
    if output.exists():raise FileExistsError(output)
    output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':main()
