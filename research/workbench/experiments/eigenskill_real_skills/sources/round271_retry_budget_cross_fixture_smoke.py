"""One frozen-interface Qwen smoke on a different historical fixture; engineering only."""
import json
import tempfile
from pathlib import Path

from round271_edit_qwen_smoke import OPS, replay
from round271_model_loop import run_instance
from round271_native_qwen_smoke_v10 import Backend, SYSTEM
from round271_native_qwen_smoke_v7 import MINIMAL, USER
from round271_native_tools import parse_calibrated_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest

OLD = ROOT / 'data/round171_real_projects/retry-budget'
OUTPUT = ROOT / 'outputs/round271_retry_budget_cross_fixture_smoke_v1.json'


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    with tempfile.TemporaryDirectory(prefix='r271-retry-smoke-') as temp:
        project = Path(temp) / 'project'
        project.mkdir()
        for src, dst in [('TASK.md', 'TASK.md'), ('solution.py', 'solution.py'), ('tests.py', 'public_tests.py')]:
            (project / dst).write_bytes((OLD / src).read_bytes())
        hidden = Path(temp) / 'hidden.py'
        hidden.write_bytes((OLD / 'tests.py').read_bytes())
        manifest = {name: digest((project / name).read_bytes()) for name in ('TASK.md', 'solution.py', 'public_tests.py')}
        wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'], allowed_ops=OPS,
                      require_failure_before_edit=True)
        backend = Backend()
        try:
            result = run_instance(wf, backend, [dict(role='system', content=SYSTEM),
                                                dict(role='user', content=USER)], 32768)
        finally:
            wf.close()
        result.update(model='Qwen3.5-0.8B', precision='BF16', condition='Format',
                      purpose='cross-fixture edit-interface engineering only',
                      caveat='Old R171 public tests are reused for final acceptance; no independent hidden test.',
                      protocol='unchanged native v10 interface and prompt',
                      original_fixture=str(OLD), initial_sha256=manifest,
                      system_sha256=digest(SYSTEM.encode()), user_sha256=digest(USER.encode()),
                      tools_sha256=digest(json.dumps(MINIMAL, sort_keys=True).encode()),
                      replay=replay(project, hidden, result, parse_calibrated_action,
                                    require_failure_before_edit=True))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'termination': result['termination'], 'decisions': result['decisions'],
                          'generated_tokens': result['generated_tokens'],
                          'accepted_edits': result['replay']['accepted_edits'],
                          'final_acceptance': result['score']['hidden_pass'], 'vwc': result['vwc'],
                          'replay': result['replay']}))


if __name__ == '__main__':
    main()
