"""Executor-owned version guard boundary checks without model inference."""
import json
import tempfile
from pathlib import Path

from round271_workflow_engine import Workflow, digest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'data/round171_real_projects/tenant-cache'
OPS = {'read_file', 'edit_file', 'write_file', 'submit'}


def workflow(root):
    project = root / 'project'
    project.mkdir()
    for src, dst in [('TASK.md', 'TASK.md'), ('solution.py', 'solution.py'), ('tests.py', 'public_tests.py')]:
        (project / dst).write_bytes((FIXTURE / src).read_bytes())
    hidden = root / 'hidden.py'
    hidden.write_bytes((FIXTURE / 'tests.py').read_bytes())
    return Workflow(project, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                    allowed_ops=OPS, allow_observed_edits=True)


def rejected(wf, expected):
    before = (wf.work / 'solution.py').read_bytes()
    try:
        wf.call('edit_file', path='solution.py', mode='replace', old='return resource',
                new='return tenant, resource')
    except ValueError as exc:
        assert str(exc) == expected, (str(exc), expected)
    else:
        raise AssertionError(f'{expected} edit accepted')
    assert (wf.work / 'solution.py').read_bytes() == before


def main():
    with tempfile.TemporaryDirectory(prefix='r271-observed-guard-') as folder:
      wf = workflow(Path(folder))
      try:
        rejected(wf, 'FILE_NOT_OBSERVED')
        seen = wf.call('read_file', path='solution.py')
        wf.call('write_file', path='solution.py', content=seen['content'] + '\n')
        rejected(wf, 'STALE_REVISION')
        reread = wf.call('read_file', path='solution.py')
        edit = wf.call('edit_file', path='solution.py', mode='replace', old='return resource',
                       new='return tenant, resource')
        assert edit['before_sha256'] == reread['sha256'] and edit['version_guard'] == 'observed_sha256'
        rejected(wf, 'FILE_NOT_OBSERVED')
        score = wf.call('submit')
        assert score['hidden_pass'] and score['final_sha256']['solution.py'] == edit['after_sha256']
        report = {'model_generations': 0, 'missing_read_rejected': True, 'stale_read_rejected': True,
                  'successful_atomic_edit': True, 'observation_consumed_after_edit': True,
                  'before_sha256': seen['sha256'], 'after_sha256': edit['after_sha256'],
                  'final_acceptance': score['hidden_pass'],
                  'scope': 'scripted old-fixture guard check only'}
      finally:
          wf.close()
    out = ROOT / 'outputs/round271_observed_guard_check_v1.json'
    if out.exists():
        raise FileExistsError(out)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
