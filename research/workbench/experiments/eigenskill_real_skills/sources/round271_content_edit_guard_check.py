"""Check the new whole-content edit guard and atomic failure behavior without inference."""
import json
import tempfile
from pathlib import Path

from round271_observed_edit_calibration_v1 import OPS, make_project
from round271_workflow_engine import Workflow
from round271_qwen_smoke import ROOT


def main():
    with tempfile.TemporaryDirectory(prefix='r271-content-guard-') as folder:
        project, hidden = make_project(Path(folder), 'tenant-cache')
        wf = Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                      allowed_ops=OPS | {'write_file'}, allow_observed_edits=True)
        try:
            content = 'def cache_key(tenant, resource):\n    return tenant, resource\n'
            initial = (wf.work / 'solution.py').read_bytes()
            try:
                wf.call('edit_file', path='solution.py', mode='overwrite', content=content)
            except ValueError as exc:
                assert str(exc) == 'FILE_NOT_OBSERVED'
            else:
                raise AssertionError('unobserved edit accepted')
            assert (wf.work / 'solution.py').read_bytes() == initial
            seen = wf.call('read_file', path='solution.py')
            wf.call('write_file', path='solution.py', content=seen['content'] + '\n')
            changed = (wf.work / 'solution.py').read_bytes()
            try:
                wf.call('edit_file', path='solution.py', mode='overwrite', content=content)
            except ValueError as exc:
                assert str(exc) == 'STALE_REVISION'
            else:
                raise AssertionError('stale edit accepted')
            assert (wf.work / 'solution.py').read_bytes() == changed
            wf.call('read_file', path='solution.py')
            edit = wf.call('edit_file', path='solution.py', mode='overwrite', content=content)
            assert wf.call('read_file', path='solution.py')['sha256'] == edit['after_sha256']
            assert wf.call('run_public_tests')['exit_code'] == 0
            score = wf.call('submit')
            assert score['hidden_pass'] and score['final_sha256']['solution.py'] == edit['after_sha256']
            report = {'model_generations': 0, 'unobserved_rejected': True, 'stale_rejected': True,
                      'rejections_left_file_unchanged': True, 'observed_edit_landed': True,
                      'post_edit_read_sha256': edit['after_sha256'],
                      'public_after_pass': True, 'final_acceptance': True,
                      'scope': 'scripted historical fixture; no independent hidden test'}
        finally:
            wf.close()
    output = ROOT / 'outputs/round271_content_edit_guard_v1.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
