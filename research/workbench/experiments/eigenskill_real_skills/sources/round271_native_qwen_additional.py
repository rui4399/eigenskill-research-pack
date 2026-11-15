"""Format-only multi-edit and TDD engineering smokes on old authored fixtures."""
import json
import sys
import tempfile
from pathlib import Path
from round271_model_loop import run_instance
from round271_native_tools import QwenCalibratedBackend,TOOLS,parse_calibrated_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow,digest

CONFIG={
  'multi_patch':dict(
    task='Repair both value(x) and double(x). Both currently subtract where they should add or multiply. Run public tests, edit solution.py, retest, submit.',
    solution='def value(x):\n    return x-1\n\ndef double(x):\n    return x-2\n',
    public='assert solution.value(2)==3\nassert solution.double(3)==6\n',
    hidden='assert solution.value(0)==1\nassert solution.double(5)==10\n',
    domain='debugging',writable=['solution.py'],
    tools=('read_file','run_public_tests','edit_replace','edit_patch','submit'),
    system='Use the available functions. Read TASK.md and solution.py. Run public tests. Fix both independent defects with a short edit_patch containing two exact replacements. Retest and submit. One function call per turn.'),
  'tdd_create':dict(
    task='TDD: value(x) should return x+1. First create candidate_tests.py proving the defect. Run it and observe failure, then fix solution.py, rerun the same candidate test, run public tests, submit.',
    solution='def value(x):\n    return x-1\n',
    public='assert solution.value(2)==3\n',hidden='assert solution.value(0)==1\n',
    domain='tdd',writable=['solution.py','candidate_tests.py'],
    tools=('read_file','run_public_tests','run_candidate_tests','edit_replace','edit_create','submit'),
    system='Use the available functions for TDD. Read TASK.md and solution.py. Create candidate_tests.py with a short Python assert testing value(2)==3. Run candidate tests to observe failure before fixing solution.py. Use edit_replace for the minimal code fix, rerun the unchanged candidate test and public tests, then submit. One function call per turn.'),
}
EXTRA={'type':'function','function':{'name':'run_candidate_tests','description':'Run the candidate_tests.py file that you created in the project.',
    'parameters':{'type':'object','properties':{}}}}

def create_fixture(root,cfg):
    project=root/'fixture';project.mkdir()
    (project/'TASK.md').write_text(cfg['task'])
    (project/'solution.py').write_text(cfg['solution'])
    header='import sys\nsys.path.insert(0,"/work")\nimport solution\n'
    (project/'public_tests.py').write_text(header+cfg['public'])
    hidden=root/'hidden.py';hidden.write_text(header+cfg['public']+cfg['hidden'])
    return project,hidden

def rerun(project,hidden,cfg,result,ops):
    wf=Workflow(project,hidden,['TASK.md','solution.py'],cfg['writable'],domain=cfg['domain'],allowed_ops=ops)
    try:
        for row in result['model_trace']:
            try:
                action=parse_calibrated_action(row['raw_output'])
                wf.call(action['op'],**action['args'])
            except (KeyError,ValueError,AssertionError,TypeError):pass
        score=wf.log[-1]['result'] if wf.closed else wf.timeout_submit()
        snapshot={name:(wf.work/name).read_text() if (wf.work/name).exists() else None for name in sorted(wf.readable|wf.writable)}
        keys=('hidden_pass','hidden_function_pass','exit_code','final_sha256')
        return dict(score_match=all(score[k]==result['score'][k] for k in keys),snapshot_match=snapshot==result['final_snapshot'],
                    accepted_edits=sum(e['op']=='edit_file' and 'result' in e for e in wf.log))
    finally:wf.close()

def main(name):
    cfg=CONFIG[name]
    output=ROOT/f'outputs/round271_native_qwen_{name}.json'
    if output.exists():raise FileExistsError(output)
    tools=[t for t in TOOLS if t['function']['name'] in cfg['tools']]
    if name=='tdd_create':tools.append(EXTRA)
    class Backend(QwenCalibratedBackend):
        def _encode(self,messages):
            return self.tokenizer.apply_chat_template(messages,tools=tools,tokenize=True,
                add_generation_prompt=True,enable_thinking=False,return_tensors='pt')
    backend=Backend();ops={'read_file','run_public_tests','run_candidate_tests','edit_file','submit'}
    with tempfile.TemporaryDirectory(prefix='r271-additional-') as folder:
        project,hidden=create_fixture(Path(folder),cfg)
        wf=Workflow(project,hidden,['TASK.md','solution.py'],cfg['writable'],domain=cfg['domain'],allowed_ops=ops)
        try:result=run_instance(wf,backend,[dict(role='system',content=cfg['system']),dict(role='user',content='Work on TASK.md.')],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture tool calibration',scenario=name,
            tools_sha256=digest(json.dumps(tools,sort_keys=True).encode()),system_sha256=digest(cfg['system'].encode()),
            initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
            replay=rerun(project,hidden,cfg,result,ops))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(scenario=name,termination=result['termination'],decisions=result['decisions'],
            accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],vwc=result['vwc'])))

if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in CONFIG:raise SystemExit('usage: round271_native_qwen_additional.py multi_patch|tdd_create')
    main(sys.argv[1])
