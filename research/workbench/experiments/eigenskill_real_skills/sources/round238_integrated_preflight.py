"""Integrate R237 into versioned development inputs; no model inference."""
import csv
import hashlib
import io
import json
from round171_real_projects import ROOT
from round183_input_preflight import sha
from round188_control_preflight import freeze
from round196_expanded_preflight import main as preflight
from round237_scenario_expansion import CASES


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source=ROOT/'data/round235_development_manifest.json'
    manifest=json.loads(source.read_text())
    previous_tasks=list(manifest['tasks'])
    validation=ROOT/'outputs/round237_scenario_validation.json'
    checks=json.loads(validation.read_text())
    assert checks['source_sha256']==digest(ROOT/'sources/round237_scenario_expansion.py')
    assert len(checks['traces'])==12
    assert all((t['result']['exit_code']==0)==(t['variant']=='gold') for t in checks['traces'])
    prefix=('Repair solution.py. Return the complete solution.py source, raw or in one Python fenced block, without explanation. Preserve signatures. '
        'The public assertions use a separately loaded solution module; do not copy their loader or tests into solution.py. No files, processes, or network access.\n\nTask:\n')
    tasks=list(previous_tasks)
    for name,c in CASES.items():
        presentation=prefix+c['task']+'\n\nsolution.py:\n'+c['buggy']+'\nPublic assertions (not solution.py):\n'+c['tests']
        tasks.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',source_round=237,
            independent_review=False,relation_review='pending',presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==74
    assert tasks[:70]==previous_tasks
    manifest.update(tasks=tasks,implemented=dict(development=74,calibration=0,final=0),
        source_manifest_sha256=digest(source),task_validation_sha256=digest(validation),
        scope='74 authored public development tasks; independence and applicability unreviewed')
    target=ROOT/'data/round238_development_manifest.json'
    freeze(target,manifest)
    prior=ROOT/'data/round235_relation_review/review_packet.json'
    old=json.loads(prior.read_text())
    rows=[]
    for task in tasks:
        requirement=task['presentation'].split('Task:\n',1)[1].split('\n\nsolution.py:\n',1)[0]
        for skill,text in old['skill_snapshots'].items():
            rows.append(dict(pair_id=sha(task['task']+'\0'+skill),task=task['task'],skill=skill,
                task_requirement=requirement,task_sha256=sha(requirement),skill_sha256=sha(text),
                relation=None,confidence=None,quoted_rule=None,rationale=None,reviewer_id=None,reviewed_at=None,status='pending'))
    assert len(rows)==len({r['pair_id'] for r in rows})==296
    previous={(r['task'],r['skill']):r for r in old['rows']}
    for row in rows:
        if (row['task'],row['skill']) in previous:
            assert row['task_sha256']==previous[row['task'],row['skill']]['task_sha256']
    folder=ROOT/'data/round238_relation_review'
    folder.mkdir(exist_ok=True)
    freeze(folder/'review_packet.json',dict(tasks=74,pairs=296,completed_independent_reviews=0,rows=rows,
        skill_snapshots=old['skill_snapshots'],source_packet_sha256=digest(prior),manifest_sha256=digest(target),
        scope='Pending actual independent review; no behavioral outputs included'))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    form=folder/'review_form.csv';assert not form.exists()
    form.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    (folder/'REVIEW_GUIDE_ZH.md').write_text(
        '# R238 适用性独立审核\n\n74个作者公开开发任务、296组任务–Skill关系全部待审；审核包不包含模型结果。\n\n'
        '阅读每条真实需求与锁定Skill全文，填写 Relevant、Irrelevant 或 Conflicting，引用具体规则并说明理由。'
        'Conflicting需要指出与需求冲突的具体规则；领域不同不能直接当作冲突。作者domain不是独立标签。'
        '填写真实reviewer_id与日期，不得虚构独立审核身份。不确定时保持待审。\n\n'
        '重叠场景需要另外进行语义族审查；此表不认证场景独立性。现有任务均为公开开发集，不得进入未见最终评估。\n',encoding='utf-8')
    family_source=ROOT/'data/round235_candidate_scenario_families.json'
    families=json.loads(family_source.read_text());assignments=list(families['assignments'])
    lookup={r['task']:r['candidate_family'] for r in assignments}
    bindings={'debug-equivalence-closure':'debug-dependency-cycle',
        'verify-revoked-signers':'verify-distinct-approvals',
        'property-comparator-order':'property-polynomial-oracle',
        'mcp-json-pointer-path':'mcp-resource-template'}
    assert all(v in lookup for v in bindings.values()),[v for v in bindings.values() if v not in lookup]
    additions=[dict(task=k,candidate_family=lookup[v],overlap_with=v,
        reason='Conservative overlap protection pending semantic review; not claimed equivalent') for k,v in bindings.items()]
    assignments.extend(dict(task=r['task'],candidate_family=r['candidate_family']) for r in additions)
    assert len(assignments)==74 and len({r['task'] for r in assignments})==74
    families.update(tasks=74,source_manifest=target.name,source_sha256=digest(target),assignments=assignments,
        candidate_families=len({r['candidate_family'] for r in assignments}),source_family_map_sha256=digest(family_source),
        added_conservative_bindings=additions)
    freeze(ROOT/'data/round238_candidate_scenario_families.json',families)
    report=ROOT/'ROUND238_EXPANDED_PREFLIGHT_2026-11-09.md'
    preflight(target,ROOT/'outputs/round238_expanded_preflight.json',report,expected_tasks=74,round_number=238)
    text=report.read_text().replace('74场景','74个作者任务').replace('74个场景','74个作者任务')
    text=text.replace('R191继续使用原22场景冻结输入，本轮不修改运行中批次。',
        '原22任务五模型批次已完成1100条。R231配对诊断使用独立冻结清单；本轮不修改其输入。')
    report.write_text(text+'\n旧70任务逐字段保留；新增4任务来自R237已执行验证。296组关系独立审核完成0；保守候选族'+str(families['candidate_families'])+'，未经独立认证。校准0/64，最终0/256。\n',encoding='utf-8')
    print(json.dumps(dict(tasks=74,checks=3700,pending_relations=296,candidate_families=families['candidate_families'],model_generations=0)))


if __name__=='__main__':main()
