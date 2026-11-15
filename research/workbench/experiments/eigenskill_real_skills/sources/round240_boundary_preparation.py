"""Freeze a public-development submission-boundary diagnostic, never rescore history."""
import copy
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main():
    original_path = ROOT / 'data/round230_development_manifest.json'
    original = json.loads(original_path.read_text())
    revised = copy.deepcopy(original)
    audit = json.loads((ROOT / 'outputs/round230_instruction_consistency.json').read_text())
    selected = {row['task'] for row in audit['changes']}
    assert len(selected) == 4
    changes = []
    for task in revised['tasks']:
        if task['task'] not in selected:
            continue
        before = task['presentation']
        instruction, rest = before.split('\n\nTask:\n', 1)
        requirement, rest = rest.split('\n\nsolution.py:\n', 1)
        source, tests = rest.split('\nPublic assertions (not solution.py):\n', 1)
        after = (instruction + '\n\nTask:\n' + requirement +
                 '\n\nBUGGY_SOURCE_START\n' + source + 'BUGGY_SOURCE_END\n\n' +
                 'READ_ONLY_TESTS_START\n' + tests + 'READ_ONLY_TESTS_END\n\n' +
                 'Return only the corrected complete solution.py source. The read-only tests are run separately; do not include them or the boundary markers in your answer.\n')
        assert source in after and tests in after and requirement in after
        task['previous_presentation_sha256'] = sha(before)
        task['presentation'] = after
        task['presentation_sha256'] = sha(after)
        changes.append(dict(task=task['task'], before_sha256=sha(before), after_sha256=sha(after),
                            source_sha256=sha(source), public_tests_sha256=sha(tests)))
    dest = ROOT / 'data/round240_development_manifest.json'
    runner = ROOT / 'sources/round240_boundary_diagnostic.py'
    log = ROOT / 'outputs/round240_boundary_preparation.json'
    assert not any(p.exists() for p in (dest, runner, log)), 'Refuse overwrite'
    text = (ROOT / 'sources/round231_paired_protocol_diagnostic.py').read_text()
    text = text.replace('R230; refuse', 'R240; refuse')
    text = text.replace('data/round226_development_manifest.json', 'data/round230_development_manifest.json')
    text = text.replace("new=json.loads((ROOT/'data/round230_development_manifest.json')", "new=json.loads((ROOT/'data/round240_development_manifest.json')")
    text = text.replace("('original',old),('revised',new)", "('current',old),('boundary',new)")
    text = text.replace("'round231_paired_protocol_diagnostic.py')", "'round231_paired_protocol_diagnostic.py','round240_boundary_diagnostic.py')")
    text = text.replace("outputs/round231_", "outputs/round240_")
    text = text.replace("[('original',226),('revised',230)]", "[('current',230),('boundary',240)]")
    compile(text, str(runner), 'exec')
    dest.write_text(json.dumps(revised, indent=2) + '\n')
    runner.write_text(text)
    payload = dict(scope='public development presentation bundle, not independent replication',
                   changes=changes, semantic_tasks=4, jobs_per_model=80,
                   source_manifest_sha256=hashlib.sha256(original_path.read_bytes()).hexdigest(),
                   manifest_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                   runner_sha256=hashlib.sha256(runner.read_bytes()).hexdigest(),
                   model_generations=0, grader_changed=False,
                   intervention='boundary markers plus terminal source-only reminder; not isolated marker effect')
    log.write_text(json.dumps(payload, indent=2) + '\n')
    print(json.dumps(payload))


if __name__ == '__main__':
    main()
