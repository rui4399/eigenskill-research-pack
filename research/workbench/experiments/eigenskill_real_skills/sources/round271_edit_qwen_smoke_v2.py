"""Revision-precondition Format-only Qwen calibration on the same old fixture."""
import json
import tempfile
from pathlib import Path
from round271_edit_qwen_smoke import OPS,fixture,replay
from round271_model_loop import run_instance
from round271_qwen_smoke import QwenBackend,ROOT
from round271_workflow_engine import Workflow,digest

SYSTEM=(
    'Return exactly one JSON object per turn: {"op":"tool","args":{...}}. No other text. '
    'Tools: read_file {"path":"TASK.md" or "solution.py"}; run_public_tests {}; '
    'edit_file {"path":"solution.py","mode":"replace","expected_revision":integer,"old":"exact code from file","new":"short replacement"}; '
    'edit_file mode patch uses "edits":[{"old":"exact code","new":"replacement"}]; '
    'edit_file mode create uses "content":"new file text". submit {}. '
    'Read the target source file before editing it. Copy its revision integer into expected_revision. '
    'The old text must appear exactly once in that source file. Keep edits short. '
    'After any edit, rerun public tests and submit. Tool feedback arrives in tool messages.'
)

def main():
    output=ROOT/'outputs/round271_edit_qwen_debugging_v2.json'
    if output.exists():raise FileExistsError(output)
    backend=QwenBackend()
    with tempfile.TemporaryDirectory(prefix='r271-edit-v2-') as folder:
        project,hidden=fixture(Path(folder))
        wf=Workflow(project,hidden,['TASK.md','solution.py'],['solution.py'],allowed_ops=OPS)
        try:
            result=run_instance(wf,backend,[dict(role='system',content=SYSTEM),dict(role='user',content='Work on TASK.md.')],32768)
        finally:wf.close()
        result.update(model='Qwen3.5-0.8B',precision='BF16',condition='Format',purpose='old-fixture interface calibration',
                      protocol='edit_file v2 revision precondition',allowed_ops=sorted(OPS),
                      initial_sha256={p:digest((project/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')},
                      system_sha256=digest(SYSTEM.encode()),replay=replay(project,hidden,result))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(termination=result['termination'],decisions=result['decisions'],generated_tokens=result['generated_tokens'],
                              accepted_edits=result['replay']['accepted_edits'],hidden_pass=result['score']['hidden_pass'],
                              vwc=result['vwc'],replay=result['replay'])))

if __name__=='__main__':main()
