"""Check frozen presentation content and execute reference grader contracts only."""
import hashlib
import json
from round171_real_projects import ROOT, CASES
from round179_project_repair import grade


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    preparation = json.loads((ROOT/'outputs/round240_boundary_preparation.json').read_text())
    old = json.loads((ROOT/'data/round230_development_manifest.json').read_text())
    new = json.loads((ROOT/'data/round240_development_manifest.json').read_text())
    assert digest(ROOT/'data/round230_development_manifest.json') == preparation['source_manifest_sha256']
    assert digest(ROOT/'data/round240_development_manifest.json') == preparation['manifest_sha256']
    assert digest(ROOT/'sources/round240_boundary_diagnostic.py') == preparation['runner_sha256']
    assert old['references'] == new['references']
    selected = {c['task'] for c in preparation['changes']}
    assert len(selected) == 4
    assert len(old['tasks']) == len(new['tasks'])
    checks = []
    for x, y in zip(old['tasks'], new['tasks']):
        assert x['task'] == y['task']
        if x['task'] not in selected:
            assert x == y
            continue
        for field in ('task_sha256','tests_sha256','buggy_sha256'):
            assert x[field] == y[field]
        case = CASES[x['task']]
        for field, start, end in [('buggy','BUGGY_SOURCE_START\n','BUGGY_SOURCE_END'),
                                  ('tests','READ_ONLY_TESTS_START\n','READ_ONLY_TESTS_END')]:
            content = y['presentation'].split(start,1)[1].split(end,1)[0]
            assert content == case[field], (x['task'],field)
        for variant in ('gold','buggy','mutant'):
            result = grade(case, case[variant])
            assert (result['exit_code'] == 0) == (variant == 'gold')
            checks.append(dict(task=x['task'], variant=variant, result=result))
    assert len(checks) == 12
    out = ROOT/'outputs/round241_boundary_contract_audit.json'
    assert not out.exists()
    out.write_text(json.dumps(dict(checks=checks, executions=12, gold_passed=4,
        buggy_rejected=4, mutant_rejected=4, model_outputs_rescored=0,
        frozen_manifest_sha256=preparation['manifest_sha256'],
        grader_sha256=digest(ROOT/'sources/round179_project_repair.py'),
        scope='known public acceptance contracts, not complete semantic correctness'),indent=2)+'\n')
    print(json.dumps(dict(executions=12,gold_passed=4,buggy_rejected=4,mutant_rejected=4,
                         model_outputs_rescored=0)))


if __name__ == '__main__':
    main()
