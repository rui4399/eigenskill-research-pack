"""Read-only paired transitions and leave-one-task-out interaction sensitivity."""
import collections
import hashlib
import itertools
import json
import math
from pathlib import Path
from round206_cross_model_controls import centered

ROOT = Path(__file__).resolve().parents[1]
TAG = 'SmolLM2-1.7B-Instruct__Qwen2.5-1.5B-Instruct__Qwen3-0.6B__Qwen3.5-0.8B'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = ROOT / ('outputs/round206_' + TAG + '_cross_model_controls.json')
    prior = json.loads(source.read_text())
    names, skills, tasks = prior['models'], prior['skills'], prior['tasks']
    data = {}
    for model in names:
        raw = ROOT / ('outputs/round191_' + model + '_control_behavior.jsonl')
        audit = json.loads((ROOT / ('outputs/round191_' + model + '_audit.json')).read_text())
        assert audit['audit_passed'] and audit['records'] == 220
        assert sha(raw) == audit['raw_sha256'] == prior['source_sha256'][model]
        rows = [json.loads(line) for line in raw.read_text().splitlines()]
        by = {(r['task'], r['condition']): r for r in rows}
        assert len(rows) == len(by) == 220
        assert {t for t, _ in by} == set(tasks)
        data[model] = by
    family_path = ROOT / 'data/round221_candidate_scenario_families.json'
    family = json.loads(family_path.read_text())
    manifest = ROOT / 'data/round221_development_manifest.json'
    assert family['source_sha256'] == sha(manifest)
    mapping = {r['task']: r['candidate_family'] for r in family['assignments']}
    groups = collections.defaultdict(list)
    for task in tasks:
        groups[mapping[task]].append(task)
    results = {}
    for baseline, previous in prior['results'].items():
        vectors = {}
        cells = []
        for mi, model in enumerate(names):
            for si, skill in enumerate(skills):
                control = 'structure-control:' + skill if baseline == 'own-structure' else baseline
                v = [int(data[model][t, skill]['success']) - int(data[model][t, control]['success']) for t in tasks]
                old = next(c for c in previous['cells'] if c['model'] == model and c['skill'] == skill)
                assert v == old['per_task_gain']
                vectors[model, skill] = v
                up, down = v.count(1), v.count(-1)
                n = up + down
                p = min(1., 2 * sum(math.comb(n, k) for k in range(min(up, down)+1)) / 2**n) if n else 1.
                cells.append(dict(model=model, skill=skill, control=control,
                    improved_tasks=[t for t, x in zip(tasks, v) if x == 1],
                    regressed_tasks=[t for t, x in zip(tasks, v) if x == -1],
                    discordant_tasks=n, gain=sum(v)/len(tasks),
                    exact_mcnemar_two_sided_unadjusted=p))
        full = centered([[sum(vectors[m, s])/len(tasks) for s in skills] for m in names])
        assert all(abs(full[i][j]-previous['double_centered_interaction'][i][j]) < 1e-12
                   for i, j in itertools.product(range(len(names)), range(len(skills))))
        deletion = []
        for omitted, task in enumerate(tasks):
            table = centered([[sum(x for k, x in enumerate(vectors[m, s]) if k != omitted)/(len(tasks)-1)
                               for s in skills] for m in names])
            deletion.append(dict(omitted_task=task, interaction=table))
        for i, j in itertools.product(range(len(names)), range(len(skills))):
            c = cells[i*len(skills)+j]
            values = [d['interaction'][i][j] for d in deletion]
            # Floating zero is not a meaningful directional effect.
            sign = lambda x: 0 if abs(x) < 1e-12 else (1 if x > 0 else -1)
            c.update(interaction=full[i][j], leave_one_out_min=min(values), leave_one_out_max=max(values),
                opposite_sign_omissions=[t for t, x in zip(tasks, values) if sign(x)*sign(full[i][j]) == -1],
                zero_omissions=[t for t, x in zip(tasks, values) if sign(x) == 0],
                max_abs_interaction_shift=max(abs(x-full[i][j]) for x in values))
        results[baseline] = dict(cells=cells, leave_one_out=deletion)
    payload = dict(source_analysis_sha256=sha(source), raw_sha256=prior['source_sha256'],
        source_code_sha256=sha(Path(__file__)), family_map_sha256=sha(family_path),
        models=names, skills=skills, tasks=tasks, candidate_groups=dict(groups), results=results,
        limitations=['Public development; post-hoc sensitivity, not independent replication.',
            'Candidate families author-defined, not independently reviewed; singleton mapping does not prove independence.',
            'Deletion ranges are sensitivity ranges, NOT confidence intervals.',
            'Exact McNemar p values are exploratory, unadjusted, with task independence not established.',
            'Low success, unreviewed applicability, and unmatched structure controls remain.',
            'No rescoring, answer cleaning, generation, or frozen protocol changes.'])
    output = ROOT / 'outputs/round224_task_influence.json'
    assert not output.exists(), 'Refuse overwrite'
    output.write_text(json.dumps(payload, indent=2)+'\n')
    lines = ['# R224：四模型逐题配对与删除敏感性分析', '',
        '只读重建880条已审计记录，原始SHA与审计及R206一致；逐题差值和交互矩阵全部重建一致。没有模型生成、答案清洗或重新评分。', '',
        f'当前22题在R221作者候选映射中对应{len(groups)}族，均为单题族；依此映射进行簇重采样不会改变统计单位。该映射不证明语义独立性。', '',
        '|对照|单元数|无修复也无损害|最大不一致题数|删除后反号单元|最小未校正精确p|',
        '|---|---:|---:|---:|---:|---:|']
    for baseline, result in results.items():
        cs = result['cells']
        lines.append(f"|{baseline}|{len(cs)}|{sum(c['discordant_tasks']==0 for c in cs)}|{max(c['discordant_tasks'] for c in cs)}|{sum(bool(c['opposite_sign_omissions']) for c in cs)}|{min(c['exact_mcnemar_two_sided_unadjusted'] for c in cs):.4f}|")
    lines += ['', '## 每个单元的实际修复与损害', '',
        '|对照|模型|Skill|修复题数|损害题数|交互pp|逐题删除范围pp|', '|---|---|---|---:|---:|---:|---|']
    for baseline, result in results.items():
        for c in result['cells']:
            lines.append(f"|{baseline}|{c['model']}|{c['skill']}|{len(c['improved_tasks'])}|{len(c['regressed_tasks'])}|{100*c['interaction']:.2f}|[{100*c['leave_one_out_min']:.2f}, {100*c['leave_one_out_max']:.2f}]|")
    lines += ['', '## 解读边界', '',
        '逐题删除范围不是置信区间；删除后符号保持也不构成显著性或复现证据。精确McNemar检验仅描述Skill与相应对照的成对成功转换，不是模型–Skill交互检验，未做多重比较校正。此前R206的交互区间仍是独立的统计产物。', '',
        '逐题修复、损害清单和全部删除矩阵见outputs/round224_task_influence.json。适用性未独立审核，不能把作者领域当作Relevant/Wrong标签。当前成功率偏低，不能仅凭模型差异推出功能机制。', '',
        '下一步等待原队列五模型完整审计，再统一分析；补齐独立适用性与场景族审核，继续建设96开发/64校准/256最终场景计划。公开开发任务不得转作未见最终测试。']
    (ROOT/'ROUND224_TASK_INFLUENCE_2026-11-09.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(json.dumps(dict(records=880, cells=48, task_deletions=22, candidate_groups=len(groups),
        summaries={b:dict(sign_reversals=sum(bool(c['opposite_sign_omissions']) for c in r['cells']),
        min_unadjusted_p=min(c['exact_mcnemar_two_sided_unadjusted'] for c in r['cells'])) for b,r in results.items()})))


if __name__ == '__main__':
    main()
