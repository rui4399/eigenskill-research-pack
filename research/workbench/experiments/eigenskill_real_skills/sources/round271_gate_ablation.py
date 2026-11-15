"""Versioned old-fixture check of the edit-before-test execution gate."""
import json
import tempfile
from pathlib import Path

from round271_content_edit_calibration import SYSTEM, USER
from round271_model_loop import run_instance
from round271_observed_edit_calibration_v1 import CASES, OPS, make_project
from round271_observed_edit_protocol import ContentBackend, TOOLS_CONTENT, parse_content_action
from round271_qwen_smoke import ROOT
from round271_workflow_engine import Workflow, digest


def make_workflow(project, hidden):
    return Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                    allowed_ops=OPS, require_failure_before_edit=False,
                    allow_observed_edits=True)


def replay(project, hidden, result):
    workflow = make_workflow(project, hidden)
    try:
        for turn in result['model_trace']:
            try:
                action = parse_content_action(turn['raw_output'])
                workflow.call(action['op'], **action['args'])
            except (ValueError, KeyError, AssertionError, TypeError):
                pass
        score = workflow.log[-1]['result'] if workflow.closed else workflow.timeout_submit()
        snapshot = {name: (workflow.work / name).read_text(encoding='utf-8')
                    if (workflow.work / name).exists() else None
                    for name in sorted(workflow.readable | workflow.writable)}
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code', 'final_sha256',
                'hidden_stdout_sha256', 'hidden_stderr_sha256')
        return {'score_match': all(score[key] == result['score'][key] for key in keys),
                'snapshot_match': snapshot == result['final_snapshot'],
                'accepted_edits': sum(row['op'] == 'edit_file' and 'result' in row
                                      for row in workflow.log)}
    finally:
        workflow.close()


def main():
    paths = {case: ROOT / 'outputs' / f'round271_gate_ablation_{case}_v1.json'
             for case in CASES}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError('gate-ablation output already exists')
    backend = ContentBackend()
    for case in CASES:
        with tempfile.TemporaryDirectory(prefix='r271-gate-ablation-') as folder:
            project, hidden = make_project(Path(folder), case)
            workflow = make_workflow(project, hidden)
            try:
                result = run_instance(workflow, backend,
                                      [dict(role='system', content=SYSTEM),
                                       dict(role='user', content=USER)], 32768)
            finally:
                workflow.close()
            result.update(case=case, model='Qwen3.5-0.8B', precision='BF16',
                          condition='Format', protocol='content-edit-no-failure-gate-v1',
                          purpose='old-fixture engineering ablation only',
                          caveat='Public tests are reused for final acceptance; no independent hidden test.',
                          initial_sha256={name: digest((project / name).read_bytes())
                                          for name in ('TASK.md', 'solution.py', 'public_tests.py')},
                          system_sha256=digest(SYSTEM.encode()),
                          user_sha256=digest(USER.encode()),
                          tools_sha256=digest(json.dumps(TOOLS_CONTENT, sort_keys=True).encode()),
                          replay=replay(project, hidden, result))
            assert result['replay']['score_match'] and result['replay']['snapshot_match']
            paths[case].write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                   encoding='utf-8')
            print(json.dumps({'case': case, 'accepted_edits': result['replay']['accepted_edits'],
                              'public_tests': result['process']['public_test_calls'],
                              'final_acceptance': result['score']['hidden_pass'],
                              'vwc': result['vwc']}), flush=True)


if __name__ == '__main__':
    main()
