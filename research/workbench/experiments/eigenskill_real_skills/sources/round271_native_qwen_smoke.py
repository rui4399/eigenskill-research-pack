"""Native-function Format-only Qwen engineering smoke on an old Debugging fixture."""
import json
import tempfile
from pathlib import Path
from round271_edit_qwen_smoke import OPS,fixture,replay
from round271_model_loop import run_instance
from round271_native_tools import QwenNativeBackend,TOOLS,parse_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow,digest

SYSTEM='Use the available tools to repair the project. Read the task and target source, run public tests, make a minimal edit, rerun tests, then submit. Call one tool per turn.'

def main():
    output=ROOT/'outputs/round271_native_qwen_debugging_v3.json'
    if output.exists():raise FileExistsError(output)
    backend=QwenNativeBackend()
    with tempfile.TemporaryDirectory(prefix='r271-native-v3-') as folder:
        project,hidden=fixture(Path(folder))
        wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS)
        try:
            result=run_instance(wf,backend,[dict(role='system',content=SYSTEM),dict(role='user',content='Work on TASK.md.')],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture tool interface calibration',
                      protocol='native Qwen tool calls + edit_file revision v3',allowed_ops=sorted(OPS),
                      initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
                      system_sha256=digest(SYSTEM.encode()),tools_sha256=digest(json.dumps(TOOLS,sort_keys=True).encode()),
                      replay=replay(project,hidden,result,parse_action))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(termination=result['termination'],decisions=result['decisions'],generated_tokens=result['generated_tokens'],
                              accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],
                              vwc=result['vwc'],replay=result['replay'])))

if __name__=='__main__':main()
