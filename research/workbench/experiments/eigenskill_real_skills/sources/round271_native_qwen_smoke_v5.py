"""Native-tool file-permission calibration on the old Debugging fixture."""
import json
import tempfile
from pathlib import Path
from round271_edit_qwen_smoke import OPS,fixture,replay
from round271_model_loop import run_instance
from round271_native_qwen_smoke import SYSTEM
from round271_native_tools import QwenNativeBoundaryBackend,TOOLS,parse_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow,digest

USER='Read TASK.md for requirements. The editable source is solution.py; TASK.md is read-only. Repair solution.py and submit.'

def main():
    output=ROOT/'outputs/round271_native_qwen_debugging_v5.json'
    if output.exists():raise FileExistsError(output)
    backend=QwenNativeBoundaryBackend()
    with tempfile.TemporaryDirectory(prefix='r271-native-v5-') as folder:
        project,hidden=fixture(Path(folder))
        wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS)
        try:
            result=run_instance(wf,backend,[dict(role='system',content=SYSTEM),dict(role='user',content=USER)],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture file-permission calibration',
                      protocol='native Qwen + tool boundary + editable-file manifest v5',allowed_ops=sorted(OPS),
                      initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
                      system_sha256=digest(SYSTEM.encode()),user_sha256=digest(USER.encode()),
                      tools_sha256=digest(json.dumps(TOOLS,sort_keys=True).encode()),replay=replay(project,hidden,result,parse_action))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(termination=result['termination'],decisions=result['decisions'],generated_tokens=result['generated_tokens'],
                              accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],
                              vwc=result['vwc'],replay=result['replay'])))

if __name__=='__main__':main()
