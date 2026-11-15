"""Version-pin outcome-free review materials; never manufacture review labels."""
import csv
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def freeze(path, text):
    if path.exists():
        assert path.read_text(encoding='utf-8-sig') == text.replace('\r\n', '\n'), path
    else:
        path.write_text(text, encoding='utf-8', newline='')


def main():
    source = ROOT / 'data/round260_development_acceptance_v5.json'
    before = source.read_bytes()
    assert sha(before) == '931ded06650bbd977f8911a49d0455b4f2a0169d5145107b4d463f3be4bb0851'
    manifest = json.loads(before)
    oldpath = ROOT / 'data/round243_relation_review/review_packet.json'
    old = json.loads(oldpath.read_text(encoding='utf-8'))
    family_path = ROOT / 'data/round243_candidate_scenario_families.json'
    family = json.loads(family_path.read_text(encoding='utf-8'))
    assigned = {a['task']: a['candidate_family'] for a in family['assignments']}
    oldrows = {(r['task'], r['skill']): r for r in old['rows']}
    folder = ROOT / 'data/round261_relation_review'
    folder.mkdir(exist_ok=True)
    rows, tasks, families = [], [], []
    for task in manifest['tasks']:
        presentation = task['presentation']
        assert sha(presentation.encode()) == task['presentation_sha256']
        requirement = presentation.split('Task:\n', 1)[1].split('\n\nsolution.py:\n', 1)[0]
        tasks.append(dict(task=task['task'], presentation=presentation,
                          presentation_sha256=task['presentation_sha256']))
        families.append(dict(task=task['task'], prior_candidate_family=assigned.get(task['task']),
                             reviewed_family=None, overlap_with=None, rationale=None,
                             reviewer_id=None, reviewed_at=None, status='pending'))
        for skill, text in old['skill_snapshots'].items():
            key = (task['task'], skill)
            if key in oldrows:
                assert oldrows[key]['task_sha256'] == sha(requirement.encode())
                assert oldrows[key]['skill_sha256'] == sha(text.encode())
            rows.append(dict(pair_id=sha((task['task']+'\0'+skill).encode()),
                             task=task['task'], skill=skill, task_requirement=requirement,
                             task_sha256=sha(requirement.encode()),
                             presentation_sha256=task['presentation_sha256'],
                             skill_sha256=sha(text.encode()), relation=None, confidence=None,
                             quoted_rule=None, rationale=None, reviewer_id=None,
                             reviewed_at=None, status='pending'))
    assert len(tasks) == len({t['task'] for t in tasks}) == 90
    assert len(rows) == len({r['pair_id'] for r in rows}) == 360
    assert len(assigned) == 78 and all(a in {t['task'] for t in tasks} for a in assigned)
    packet = dict(manifest_sha256=sha(before), source_packet_sha256=sha(oldpath.read_bytes()),
                  tasks=tasks, rows=rows, skill_snapshots=old['skill_snapshots'],
                  completed_independent_reviews=0,
                  scope='Public development data only; no model outputs or author domain labels included')
    freeze(folder/'review_packet.json', json.dumps(packet, ensure_ascii=False, indent=2)+'\n')
    for name, records in [('review_form.csv', rows), ('scenario_family_review.csv', families)]:
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
        freeze(folder/name, stream.getvalue())
    guide = '''# 90题开发集审核说明

本包绑定 R260 验收 v5 清单。含90道作者开发题和360组任务–Skill关系；独立审核完成数为0。包中不含模型输出、成功率、作者domain或推荐Skill标签。任务名称与内容可能提示领域，因此这里只能称结果盲审，不能声称完全双盲。

先在review_packet.json中阅读完整任务、缺陷源码、公开断言以及锁定Skill全文，再填写review_form.csv。Relevant须指出有助于解决该任务的具体操作规则；Irrelevant须说明规则为何不提供适用决策信息；Conflicting须引用与明确任务要求冲突的规则，不能只凭领域不同判定。保留引用、理由、信心、真实审核人及时间；证据不足时保持pending。不得把同一作者的复查登记为独立审核，也不得虚构审核身份。

scenario_family_review.csv另行检查场景依赖。前78题保留旧版候选族供审查，不是独立性认证；新增12题的族为空，必须检查与全部既有题的语义、算法、接口及生成模板重叠，不能自动各增加一个独立样本。候选族可以合并或重分，需记录理由及审核人。若同一人同时看见候选族，不应声称族标注未受旧标签影响。

这些数据均已公开或在研究中使用，仅用于开发。不能改称未见校准集或最终测试集。不要改原始清单及正在生成的R251输入。本包不恢复R63/R64长文档损害结论，也不证明任何模型行为收益。
'''
    freeze(folder/'REVIEW_GUIDE_ZH.md', guide)
    assert source.read_bytes() == before
    summary = dict(tasks=90, pending_relations=360, completed_independent_reviews=0,
                   prior_assigned_tasks=78, prior_candidate_families=len(set(assigned.values())),
                   unassigned_new_tasks=[r['task'] for r in families if r['prior_candidate_family'] is None],
                   manifest_sha256=sha(before), model_generations=0,
                   artifact_sha256={p.name: sha(p.read_bytes()) for p in sorted(folder.iterdir())})
    freeze(ROOT/'outputs/round261_review_refresh.json', json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()

