"""Consolidate implemented development tasks; export model-visible tests without loader."""
import hashlib
import json
from collections import Counter
from round171_real_projects import ROOT, CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181, SKILLS


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main():
    rows = []
    for round_id, cases in [(171, C171), (173, C173), (181, C181)]:
        for name, case in cases.items():
            domain = case.get('domain', 'debugging')
            # Public assertions reference solution.*; the import loader belongs only
            # to the executor and is deliberately excluded from model presentation.
            presentation = ('Repair solution.py. Return the complete solution.py source, '
                            'raw or in one Python fenced block, without explanation. '
                            'Preserve signatures. The public assertions use a separately '
                            'loaded solution module; do not copy their loader or tests into '
                            'solution.py. No files, processes, or network access.\n\n'
                            'Task:\n' + case['task'] + '\n\nsolution.py:\n' + case['buggy']
                            + '\nPublic assertions (not solution.py):\n' + case['tests'])
            assert 'importlib.util' not in presentation
            assert 'spec_from_file_location' not in presentation
            rows.append(dict(task=name, source_round=round_id, domain=domain,
                             cluster=case.get('cluster', name), split='development',
                             independent_review=False, proposed_skill=SKILLS[domain],
                             relation_review='pending', presentation=presentation,
                             presentation_sha256=sha(presentation),
                             task_sha256=sha(case['task']), tests_sha256=sha(case['tests']),
                             buggy_sha256=sha(case['buggy'])))
    assert len(rows) == len({r['task'] for r in rows}) == 18
    out = ROOT / 'data/round182_development_manifest.json'
    payload = dict(protocol_version='development-source-repair-v2',
                   scope='authored public development tasks; no independent review',
                   model_generations=0, tasks=rows,
                   counts=dict(Counter(r['domain'] for r in rows)),
                   target=dict(development=96, calibration=64, final=256),
                   implemented=dict(development=len(rows), calibration=0, final=0))
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if out.exists() and out.read_text() != encoded:
        raise RuntimeError('refuse changing frozen manifest')
    out.write_text(encoded)
    review = ROOT / 'data/round182_relation_review.jsonl'
    entries = [dict(task=r['task'], task_sha256=r['task_sha256'], skill=s,
                    proposed_relation='Relevant' if s == r['proposed_skill'] else 'Unresolved',
                    final_relation=None, reviewer=None, rationale=None,
                    status='awaiting_independent_review') for r in rows for s in SKILLS.values()]
    text = ''.join(json.dumps(e) + '\n' for e in entries)
    if review.exists() and review.read_text() != text:
        raise RuntimeError('refuse overwriting review work')
    review.write_text(text)
    print(json.dumps(dict(tasks=len(rows), counts=payload['counts'],
                          relations_pending=len(entries), manifest_sha256=sha(encoded))))


if __name__ == '__main__':
    main()
