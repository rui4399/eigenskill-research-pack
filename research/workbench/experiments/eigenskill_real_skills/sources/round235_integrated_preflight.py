"""Integrate revised instructions and 70 authored tasks; no GPU inference."""
import csv
import hashlib
import io
import json
from round171_real_projects import ROOT
from round183_input_preflight import sha
from round188_control_preflight import freeze
from round196_expanded_preflight import main as preflight
from round232_scenario_expansion import CASES

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    source=ROOT/'data/round230_development_manifest.json'
    manifest=json.loads(source.read_text())
    tasks=list(manifest['tasks'])
    prefix=('Repair solution.py. Return the complete solution.py source, raw or in one Python fenced block, without explanation. Preserve signatures. '
        'The public assertions use a separately loaded solution module; do not copy their loader or tests into solution.py. No files, processes, or network access.\n\nTask:\n')
    for name,c in CASES.items():
        presentation=prefix+c['task']+'\n\nsolution.py:\n'+c['buggy']+'\nPublic assertions (not solution.py):\n'+c['tests']
        tasks.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',source_round=232,
            independent_review=False,relation_review='pending',presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==70
    manifest.update(tasks=tasks,implemented=dict(development=70,calibration=0,final=0),
        source_manifest_sha256=digest(source),scope='70 authored public development tasks; independence and applicability unreviewed')
    target=ROOT/'data/round235_development_manifest.json'
    freeze(target,manifest)
    prior=ROOT/'data/round226_relation_review/review_packet.json'
    old=json.loads(prior.read_text())
    oldrows={(r['task'],r['skill']):r for r in old['rows']}
    rows=[]
    changed=[]
    for task in tasks:
        requirement=task['presentation'].split('Task:\n',1)[1].split('\n\nsolution.py:\n',1)[0]
        assert sha(task['presentation'])==task['presentation_sha256']
        for skill,text in old['skill_snapshots'].items():
            previous=oldrows.get((task['task'],skill))
            row=dict(pair_id=sha(task['task']+'\0'+skill),task=task['task'],skill=skill,
                task_requirement=requirement,task_sha256=sha(requirement),skill_sha256=sha(text),
                relation=None,confidence=None,quoted_rule=None,rationale=None,reviewer_id=None,reviewed_at=None,status='pending')
            if previous and previous['task_sha256']!=row['task_sha256']:
                row['previous_task_sha256']=previous['task_sha256']
                changed.append(dict(task=task['task'],skill=skill))
            rows.append(row)
    assert len(rows)==len({r['pair_id'] for r in rows})==280
    assert len(changed)==16
    folder=ROOT/'data/round235_relation_review'
    folder.mkdir(exist_ok=True)
    freeze(folder/'review_packet.json',dict(tasks=70,pairs=280,completed_independent_reviews=0,rows=rows,
        skill_snapshots=old['skill_snapshots'],source_packet_sha256=digest(prior),manifest_sha256=digest(target),
        revised_requirement_pairs=changed,scope='Pending actual independent review; no behavioral outputs included'))
    fields=list(dict.fromkeys(k for row in rows for k in row))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    form=folder/'review_form.csv'
    assert not form.exists()
    form.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    guide=(ROOT/'data/round226_relation_review/REVIEW_GUIDE_ZH.md').read_text(encoding='utf-8')
    guide=guide.replace('66个作者编写的公开开发场景，以及264个Skill–任务配对','70个作者编写的公开开发任务，以及280个Skill–任务配对').replace('当前22场景的模型开发运行已经启动','原22任务五模型开发批次已经完成')
    guide='本包70个作者公开开发任务、280组关系全部待审。四个修复任务需求已同步R230；旧审核包保留。新增任务也不得直接视为独立场景。\n\n'+guide
    (folder/'REVIEW_GUIDE_ZH.md').write_text(guide,encoding='utf-8')
    family_source=ROOT/'data/round226_candidate_scenario_families.json'
    families=json.loads(family_source.read_text())
    assignments=list(families['assignments'])
    lookup={r['task']:r['candidate_family'] for r in assignments}
    bindings={'debug-two-complement':'money-rounding','verify-conflicting-writes':'verify-artifact-revision',
        'property-polynomial-oracle':'property-finite-difference','mcp-line-buffer':'property-chunk-reassembly'}
    # Overlap protection is deliberately conservative, pending actual semantic review.
    assert all(v in lookup for v in bindings.values()), sorted(lookup)
    additions=[dict(task=k,candidate_family=lookup[v],overlap_with=v,
        reason='Conservative overlap protection; not an independence certification') for k,v in bindings.items()]
    assignments.extend(dict(task=r['task'],candidate_family=r['candidate_family']) for r in additions)
    assert len(assignments)==70
    families.update(tasks=70,source_manifest=target.name,source_sha256=digest(target),assignments=assignments,
        candidate_families=len({r['candidate_family'] for r in assignments}),source_family_map_sha256=digest(family_source),
        added_conservative_bindings=additions)
    freeze(ROOT/'data/round235_candidate_scenario_families.json',families)
    report=ROOT/'ROUND235_EXPANDED_PREFLIGHT_2026-11-09.md'
    preflight(target,ROOT/'outputs/round235_expanded_preflight.json',report,expected_tasks=70,round_number=235)
    text=report.read_text().replace('70场景','70个作者任务').replace('70个场景','70个作者任务')
    text=text.replace('R191继续使用原22场景冻结输入，本轮不修改运行中批次。',
        '原22任务五模型批次已完成1100条。当前R231配对诊断使用冻结的独立清单，本轮不改变该批次。')
    text+='\n本轮同步了4个需求修复任务的16组审核文本及哈希；280组适用性审核完成0。70任务保守归入'+str(families['candidate_families'])+'个候选族，未经独立认证。校准0/64，最终0/256；本轮新增模型生成0。\n'
    report.write_text(text,encoding='utf-8')
    print(json.dumps(dict(tasks=70,checks=3500,pending_relations=280,candidate_families=families['candidate_families'],model_generations=0)))

if __name__=='__main__':main()

