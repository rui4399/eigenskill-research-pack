"""Integrate 30 development scenes without altering live frozen inputs."""
import csv
import hashlib
import io
import json
from round171_real_projects import ROOT
from round190_scenario_expansion import CASES as C190
from round194_scenario_expansion import CASES as C194
from round188_control_preflight import freeze

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()

def main():
    base=ROOT/'data/round188_control_manifest_v2.json'
    manifest=json.loads(base.read_text())
    tasks=list(manifest['tasks'])
    for number,cases in [(190,C190),(194,C194)]:
        for name,c in cases.items():
            presentation=('Repair solution.py. Return the complete solution.py source, '
                'raw or in one Python fenced block, without explanation. Preserve signatures. '
                'The public assertions use a separately loaded solution module; do not copy '
                'their loader or tests into solution.py. No files, processes, or network access.\n\n'
                'Task:\n'+c['task']+'\n\nsolution.py:\n'+c['buggy']
                +'\nPublic assertions (not solution.py):\n'+c['tests'])
            tasks.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',
                source_round=number,independent_review=False,relation_review='pending',
                presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==30
    assert len({t['cluster'] for t in tasks})==30
    manifest.update(tasks=tasks,implemented=dict(development=30,calibration=0,final=0),
        source_manifest_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
        scope='30 authored public development scenes; no model generation or tokenizer preflight for this expanded manifest')
    freeze(ROOT/'data/round195_development_manifest.json',manifest)

    oldpath=ROOT/'data/round193_relation_review/review_packet.json'
    old=json.loads(oldpath.read_text())
    # Extend exact prior task requirements, preserving stable IDs and source text.
    rows=list(old['rows'])
    texts=old['skill_snapshots']
    for name,c in C194.items():
        for skill,text in texts.items():
            rows.append(dict(pair_id=sha(name+'\0'+skill),task=name,skill=skill,
                task_requirement=c['task'],task_sha256=sha(c['task']),skill_sha256=sha(text),
                relation=None,confidence=None,quoted_rule=None,rationale=None,
                reviewer_id=None,reviewed_at=None,status='pending'))
    assert len(rows)==len({r['pair_id'] for r in rows})==120
    assert {r['task'] for r in rows}=={t['task'] for t in tasks}
    # No independence claim is derived from an edited review form.
    assert all(r['status']=='pending' and r['relation'] is None for r in rows)
    folder=ROOT/'data/round195_relation_review';folder.mkdir(exist_ok=True)
    packet=dict(tasks=30,pairs=120,completed_independent_reviews=0,rows=rows,
        skill_snapshots=texts,source_packet_sha256=hashlib.sha256(oldpath.read_bytes()).hexdigest(),
        scope='outcome-free pending author task packet; no model scores or author domains')
    freeze(folder/'review_packet.json',packet)
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows)
    target=folder/'review_form.csv'
    if target.exists():
        assert target.read_text(encoding='utf-8-sig')==stream.getvalue().replace('\r\n','\n'),'refuse overwrite review edits'
    else:
        target.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    result=dict(tasks=30,conditions=len(manifest['references']),pending_pairs=120,
        independent_reviews=0,model_generations=0,tokenizer_checks=0,
        manifest_sha256=hashlib.sha256((ROOT/'data/round195_development_manifest.json').read_bytes()).hexdigest(),
        review_sha256=hashlib.sha256((folder/'review_packet.json').read_bytes()).hexdigest())
    freeze(ROOT/'outputs/round195_integration.json',result)
    print(json.dumps(result))

if __name__=='__main__':main()
