"""Old-fixture, Format-only Qwen tool-interface calibration. No Skill efficacy claim."""
import json
import tempfile
from pathlib import Path
from round271_model_loop import run_instance
from round271_qwen_smoke import QwenBackend,MODEL,ROOT
from round271_workflow_engine import Workflow,digest

OPS={'read_file','run_public_tests','edit_file','submit'}
SYSTEM=(
    'Work on the project with exactly one JSON tool action per response, no Markdown or explanation. '
    'Available actions: read_file {"path":"TASK.md" or "solution.py"}; run_public_tests {}; '
    'edit_file {"path":"solution.py","mode":"replace","expected_sha256":"SHA256 from read_file",'
    '"old":"exact existing snippet","new":"short replacement"}; '
    'edit_file mode patch uses "edits":[{"old":"exact snippet","new":"replacement"}]; '
    'edit_file mode create uses "content":"source text" and "expected_sha256":null; submit {}. '
    'Wrap each as {"op":"tool_name","args":{...}}. '
    'Read TASK.md and solution.py, run public tests, make a short local edit using the file hash, rerun tests, then submit. '
    'Tool results arrive as tool messages. Keep edits short and do not reproduce the whole file.'
)

def fixture(root):
    project=root/'fixture';project.mkdir()
    (project/'TASK.md').write_text('Fix value(x): expected x+1. Run the public test before and after any change.')
    (project/'solution.py').write_text('def value(x):\n    return x-1\n')
    public='import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n'
    (project/'public_tests.py').write_text(public)
    hidden=root/'hidden.py';hidden.write_text(public+'assert solution.value(0)==1\n')
    return project,hidden

def replay(project,hidden,result,parser=json.loads,require_failure_before_edit=False):
    wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS,
                require_failure_before_edit=require_failure_before_edit)
    try:
        for step in result['model_trace']:
            raw=step.get('raw_output')
            if not raw:continue
            try:
                action=parser(raw)
                wf.call(action['op'],**action['args'])
            except (ValueError,KeyError,AssertionError,TypeError):pass
        if not wf.closed:score=wf.timeout_submit()
        else:score=wf.log[-1]['result']
        keys=('hidden_pass','hidden_function_pass','exit_code','final_sha256','hidden_stdout_sha256','hidden_stderr_sha256')
        snapshot={name:(wf.work/name).read_text() if (wf.work/name).exists() else None for name in sorted(wf.readable|wf.writable)}
        return dict(score_match=all(score[k]==result['score'][k] for k in keys),snapshot_match=snapshot==result['final_snapshot'],
                    accepted_edits=len([e for e in wf.log if e['op']=='edit_file' and 'result' in e]))
    finally:wf.close()

def main():
    output=ROOT/'outputs/round271_edit_qwen_debugging_v1.json'
    if output.exists():raise FileExistsError(output)
    backend=QwenBackend()
    with tempfile.TemporaryDirectory(prefix='r271-edit-qwen-') as folder:
        project,hidden=fixture(Path(folder))
        wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS)
        try:
            result=run_instance(wf,backend,[dict(role='system',content=SYSTEM),dict(role='user',content='Work on TASK.md.')],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture tool interface calibration',
                      protocol='edit_file v1',allowed_ops=sorted(OPS),initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
                      system_sha256=digest(SYSTEM.encode()),replay=replay(project,hidden,result))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(termination=result['termination'],decisions=result['decisions'],generated_tokens=result['generated_tokens'],
                              accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],
                              vwc=result['vwc'],replay=result['replay'])))

if __name__=='__main__':main()
