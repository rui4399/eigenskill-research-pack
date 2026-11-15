"""Integrate four validated scenes and gate the 54-scene matrix on CPU."""
import csv
import hashlib
import io
import json
from round171_real_projects import ROOT
from round183_input_preflight import sha
from round188_control_preflight import freeze
from round196_expanded_preflight import main as preflight
from round213_scenario_expansion import CASES

def main():
    source=ROOT/'data/round211_development_manifest.json'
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
            source_round=213,independent_review=False,relation_review='pending',
            presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==54
    # Cluster strings are identifiers, not proof of semantic independence.
    manifest.update(tasks=tasks,implemented=dict(development=54,calibration=0,final=0),
        source_manifest_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        scope='54 authored public development scenes; model generations not implied')
    target=ROOT/'data/round214_development_manifest.json'
    freeze(target,manifest)
    oldpath=ROOT/'data/round211_relation_review/review_packet.json'
    old=json.loads(oldpath.read_text())
    rows=list(old['rows'])
    for name,c in CASES.items():
        for skill,text in old['skill_snapshots'].items():
            rows.append(dict(pair_id=sha(name+'\0'+skill),task=name,skill=skill,
                task_requirement=c['task'],task_sha256=sha(c['task']),skill_sha256=sha(text),
                relation=None,confidence=None,quoted_rule=None,rationale=None,
                reviewer_id=None,reviewed_at=None,status='pending'))
    assert len(rows)==len({r['pair_id'] for r in rows})==216
    assert {r['task'] for r in rows}=={t['task'] for t in tasks}
    folder=ROOT/'data/round214_relation_review';folder.mkdir(exist_ok=True)
    freeze(folder/'review_packet.json',dict(tasks=54,pairs=216,completed_independent_reviews=0,
        rows=rows,skill_snapshots=old['skill_snapshots'],
        source_packet_sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest(),
        scope='pending review; no model outcomes or author domain labels; task names may cue domains'))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    form=folder/'review_form.csv'
    if form.exists():
        assert form.read_text(encoding='utf-8-sig')==stream.getvalue().replace('\r\n','\n'),'refuse overwrite review edits'
    else:
        form.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    preflight(target,ROOT/'outputs/round214_expanded_preflight.json',
        ROOT/'ROUND214_EXPANDED_PREFLIGHT_2026-11-09.md',expected_tasks=54,round_number=214)
    print(json.dumps(dict(tasks=54,pending_relation_pairs=216,model_generations=0,checks=2700)))

if __name__=='__main__':
    main()



