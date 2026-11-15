"""Outcome-blind family review materials; lexical overlap is only triage."""
import hashlib
import itertools
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = [ROOT / 'data' / n for n in (
        'round226_development_manifest.json',
        'round226_candidate_scenario_families.json',
        'round226_relation_review/review_packet.json')]
    manifest, families, relations = [json.loads(p.read_text(encoding='utf-8')) for p in paths]
    tasks = {t['task']: t for t in manifest['tasks']}
    assignments = {a['task']: a['candidate_family'] for a in families['assignments']}
    assert len(tasks) == len(assignments) == 66 and tasks.keys() == assignments.keys()
    assert families['source_sha256'] == hashlib.sha256(paths[0].read_bytes()).hexdigest()
    requirements = {}
    for row in relations['rows']:
        assert row['status'] == 'pending'
        text = row['task_requirement']
        assert requirements.setdefault(row['task'], text) == text
    assert requirements.keys() == tasks.keys()
    groups = defaultdict(list)
    for name, family in assignments.items():
        groups[family].append(name)
    stop = set('the a an is are to of and or in for with return input inputs repair this that as be all each if by from on not no must'.split())
    words = {n: set(re.findall(r'[a-z][a-z_]+', text.lower())) - stop
             for n, text in requirements.items()}
    candidates = []
    for a, b in itertools.combinations(sorted(tasks), 2):
        if assignments[a] == assignments[b]:
            continue
        shared = words[a] & words[b]
        score = len(shared) / max(1, len(words[a] | words[b]))
        candidates.append(dict(task_a=a, task_b=b, lexical_jaccard=score,
                               shared_words=sorted(shared), review_status='pending'))
    candidates.sort(key=lambda x: (-x['lexical_jaccard'], x['task_a'], x['task_b']))
    packet = dict(scope='Outcome-blind author preparation; not independent review or semantic deduplication',
                  source_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  tasks=66, candidate_families=len(groups),
                  author_domains=dict(Counter(t['domain'] for t in tasks.values())),
                  completed_independent_reviews=0,
                  families=[dict(candidate_family=f, tasks=[dict(task=n, author_domain=tasks[n]['domain'],
                            requirement=requirements[n], relation=None,
                            full_task_presentation=tasks[n]['presentation'],
                            presentation_sha256=tasks[n]['presentation_sha256']) for n in names],
                            reviewer_id=None, review_status='pending', decision=None, rationale=None)
                            for f, names in sorted(groups.items())],
                  cross_family_pairs_ranked_for_review=candidates,
                  cautions=['Lexical similarity is not a semantic independence test.',
                            'Low overlap does not establish independence.',
                            'Author domain does not determine Skill applicability.',
                            'All public development tasks remain excluded from unseen evaluation.'])
    out = ROOT / 'data/round227_family_review_packet.json'
    assert not out.exists(), 'Refuse overwrite of review artifact'
    out.write_text(json.dumps(packet, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    lines = ['# R227：场景族审核准备与样本量边界', '',
             '本轮只读取任务、关系待审包与候选场景族，不读取模型输出。不新增模型生成，不改冻结输入，也不替代独立审核。', '',
             f'66个作者任务当前保守归为{len(groups)}个候选场景族。四个作者领域任务数为：'+str(packet['author_domains'])+'。作者领域不等于Skill适用性。', '',
             '## 多任务候选场景族', '', '|候选场景族|任务|', '|---|---|']
    for f, names in sorted(groups.items()):
        if len(names)>1:
            lines.append('|'+f+'|'+'、'.join(names)+'|')
    lines += ['', '## 跨族复核优先队列', '',
              '以下为需求文本词集合Jaccard最高的15组，仅用于安排人工复核顺序。相似不代表必须合并；不相似也不证明独立。尚未据此修改任何场景族。', '',
              '|任务A|任务B|词集合重合率|', '|---|---|---:|']
    for c in candidates[:15]:
        lines.append(f"|{c['task_a']}|{c['task_b']}|{c['lexical_jaccard']:.3f}|")
    lines += ['', '## 审核与推进规则', '',
              '审核者逐族检查核心决策、失败模式、测试预言机和解法是否高度共享，提出保留、合并或拆分，并记录理由及身份。跨族队列之外仍需覆盖全部任务，不能只审最高相似项。所有相关变体绑定同一数据划分。', '',
              '当前独立场景数量尚未确认，不能用66任务或50候选族宣称达到96个独立开发场景。264组适用关系全待审；校准0/64，最终0/256。当前资料没有独立审核者结论，不填造审核身份或标签。', '',
              '下一批任务优先补充新的决策机制与失败类型，先与此包做语义重叠审核，再纳入开发清单。现有低成功率仍需先检查任务与输出协议适配，再考虑预测器或机制实验。', '']
    report = ROOT / 'ROUND227_FAMILY_REVIEW_2026-11-09.md'
    assert not report.exists()
    report.write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps(dict(tasks=66, candidate_families=len(groups),
                         multi_task_families=sum(len(v)>1 for v in groups.values()),
                         cross_family_pairs=len(candidates), model_generations=0)))


if __name__ == '__main__':
    main()
