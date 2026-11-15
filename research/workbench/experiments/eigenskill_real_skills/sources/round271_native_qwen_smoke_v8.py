"""Constrained normalization of one native tool call on an old fixture."""
import json
import tempfile
from pathlib import Path
from round271_edit_qwen_smoke import OPS,fixture,replay
from round271_model_loop import run_instance
from round271_native_qwen_smoke_v7 import MINIMAL,SYSTEM,USER
from round271_native_tools import QwenCalibratedBackend,parse_calibrated_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow,digest

class Backend(QwenCalibratedBackend):
    def _encode(self,messages):
        return self.tokenizer.apply_chat_template(messages,tools=MINIMAL,tokenize=True,
            add_generation_prompt=True,enable_thinking=False,return_tensors='pt')

def main():
    output=ROOT/'outputs/round271_native_qwen_debugging_v8.json'
    if output.exists():raise FileExistsError(output)
    backend=Backend()
    with tempfile.TemporaryDirectory(prefix='r271-native-v8-') as folder:
        project,hidden=fixture(Path(folder))
        wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS)
        try:result=run_instance(wf,backend,[dict(role='system',content=SYSTEM),dict(role='user',content=USER)],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture parser calibration',
                      protocol='native tool v8 one-call calibrated parser',allowed_ops=sorted(OPS),
                      initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
                      system_sha256=digest(SYSTEM.encode()),user_sha256=digest(USER.encode()),
                      tools_sha256=digest(json.dumps(MINIMAL,sort_keys=True).encode()),replay=replay(project,hidden,result,parse_calibrated_action))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(termination=result['termination'],decisions=result['decisions'],generated_tokens=result['generated_tokens'],
                              accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],
                              vwc=result['vwc'],replay=result['replay'])))

if __name__=='__main__':main()
