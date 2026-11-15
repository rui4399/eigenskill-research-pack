"""Integrate 62 public development tasks without changing the running matrix."""
import csv
import hashlib
import io
import json
from round171_real_projects import ROOT
from round183_input_preflight import sha
from round188_control_preflight import freeze
from round196_expanded_preflight import main as preflight
from round220_scenario_expansion import CASES

def main():
    source=ROOT/'data/round218_development_manifest.json'
    manifest=json.loads(source.read_text())
    tasks=list(manifest['tasks'])
    for name,c in CASES.items():
        presentation=('Repair solution.py. Return the complete solution.py source, '
            'raw or in one Python fenced block, without explanation. Preserve signatures. '
            'The public assertions use a separately loaded solution module; do not copy '
            'their loader or tests into solution.py. No files, processes, or network access.\n\n'
            'Task:\n'+c['task']+'\n\nsolution.py:\n'+c['buggy']
            +'\nPublic assertions (not solution.py):\n'+c['tests'])
        tasks.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',
            source_round=220,independent_review=False,relation_review='pending',
            presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==62
    manifest.update(tasks=tasks,implemented=dict(development=62,calibration=0,final=0),
        source_manifest_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        scope='62 authored public development tasks; not 62 independently reviewed semantic scenarios')
    target=ROOT/'data/round221_development_manifest.json'
    freeze(target,manifest)
    oldpath=ROOT/'data/round218_relation_review/review_packet.json'
    old=json.loads(oldpath.read_text())
    rows=list(old['rows'])
    for name,c in CASES.items():
        for skill,text in old['skill_snapshots'].items():
            rows.append(dict(pair_id=sha(name+'\0'+skill),task=name,skill=skill,
                task_requirement=c['task'],task_sha256=sha(c['task']),skill_sha256=sha(text),
                relation=None,confidence=None,quoted_rule=None,rationale=None,
                reviewer_id=None,reviewed_at=None,status='pending'))
    assert len(rows)==len({r['pair_id'] for r in rows})==248
    assert {r['task'] for r in rows}=={t['task'] for t in tasks}
    folder=ROOT/'data/round221_relation_review';folder.mkdir(exist_ok=True)
    freeze(folder/'review_packet.json',dict(tasks=62,pairs=248,completed_independent_reviews=0,
        rows=rows,skill_snapshots=old['skill_snapshots'],
        source_packet_sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest(),
        scope='pending independent review; no model outcomes; task names may cue domains'))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    form=folder/'review_form.csv'
    if form.exists():assert form.read_text(encoding='utf-8-sig')==stream.getvalue().replace('\r\n','\n')
    else:form.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    guide=(ROOT/'data/round218_relation_review/REVIEW_GUIDE_ZH.md').read_text(encoding='utf-8')
    guide=guide.replace('58个作者编写的公开开发场景，以及232个Skill–任务配对',
        '62个作者编写的公开开发场景，以及248个Skill–任务配对')
    guidepath=folder/'REVIEW_GUIDE_ZH.md'
    if guidepath.exists():
        current=guidepath.read_text(encoding='utf-8')
        assert current==guide or current==(ROOT/'data/round218_relation_review/REVIEW_GUIDE_ZH.md').read_text(encoding='utf-8')
    guidepath.write_text(guide,encoding='utf-8')
    prior=ROOT/'data/round218_candidate_scenario_families.json'
    families=json.loads(prior.read_text())
    assignments=list(families['assignments'])
    lookup={r['task']:r['candidate_family'] for r in assignments}
    newfamilies={
        'debug-stable-priority':lookup['property-sort-oracle'],
        'verify-error-budget':lookup['debug-weighted-batch-mean'],
        'property-cyclic-order-oracle':lookup['property-permutation-inverse'],
        'mcp-subscription-lifecycle':'local-subscription-lifecycle-reset'}
    assignments.extend(dict(task=n,candidate_family=f) for n,f in newfamilies.items())
    assert len(assignments)==len({r['task'] for r in assignments})==62
    assert {r['task'] for r in assignments}=={t['task'] for t in tasks}
    families.update(source_manifest=target.name,source_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
        tasks=62,candidate_families=len({r['candidate_family'] for r in assignments}),assignments=assignments,
        source_family_map_sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),
        added_conservative_bindings=[
            dict(task='debug-stable-priority',with_task='property-sort-oracle',reason='Ordering and stability contracts; conservative grouping pending review.'),
            dict(task='verify-error-budget',with_task='debug-weighted-batch-mean',reason='Pooled counts versus averaging partition rates; tolerance task concerns a different threshold reference.'),
            dict(task='property-cyclic-order-oracle',with_task='property-permutation-inverse',reason='Sequence permutation contract; coordinate rotation is geometric rather than cyclic-list order.')])
    freeze(ROOT/'data/round221_candidate_scenario_families.json',families)
    preflight(target,ROOT/'outputs/round221_expanded_preflight.json',
        ROOT/'ROUND221_EXPANDED_PREFLIGHT_2026-11-09.md',expected_tasks=62,round_number=221)
    print(json.dumps(dict(tasks=62,pending_relation_pairs=248,candidate_families=families['candidate_families'],checks=3100,model_generations=0)))

if __name__=='__main__':main()
