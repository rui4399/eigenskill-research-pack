"""Recompute prior evidence using semantic questions as sampling units. No GPU."""
import json
from pathlib import Path
from collections import defaultdict
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
tasks = json.loads((OUT / 'round81_unseen_relevant_four_positions.json').read_text(encoding='utf-8'))
by_id = {t['id']: t for t in tasks}
groups = defaultdict(list)
for t in tasks:
    groups[t['pair_id']].append(t)
equivalent = all(len({t['rewrite'] for t in ts}) == 1 and
                 len({tuple(sorted(t['options'].values())) for t in ts}) == 1 and
                 len({t['options'][t['gold']] for t in ts}) == 1 for ts in groups.values())
rows = [json.loads(s) for s in (OUT / 'round146_qwen35_averaged_transfer').read_text().splitlines()]
# First map labels back to answer text, then average scores across all rotations.
scores = defaultdict(lambda: defaultdict(list))
variant_scores = defaultdict(lambda: defaultdict(list))
for r in rows:
    t = by_id[r['target_id']]
    for k, v in r['scores'].items():
        answer = t['options'][k]
        scores[(t['pair_id'], r['intervention'])][answer].append(v)
        variant_scores[(t['id'], r['intervention'])][answer].append(v)
correct = {}
for (pair, condition), values in scores.items():
    prediction = max(values, key=lambda k: np.mean(values[k]))
    t = groups[pair][0]
    correct[(pair, condition)] = int(prediction == t['options'][t['gold']])
pairs = sorted({p for p, _ in correct})
conditions = sorted({c for _, c in correct})
rng = np.random.default_rng(20261108)
indices = rng.integers(0, len(pairs), (20000, len(pairs)))
def contrast(a, b):
    d = np.array([correct[p, a] - correct[p, b] for p in pairs], dtype=float)
    return {'pp': float(100*d.mean()), 'paired_cluster_ci95_pp': (100*np.quantile(d[indices].mean(1), [.025, .975])).tolist()}
results = {c: {'semantic_correct': sum(correct[p,c] for p in pairs), 'semantic_n':len(pairs),
               'vs_baseline': contrast(c,'baseline')} for c in conditions}
# Alternative estimand: expected accuracy over rotations, clustered by semantic question.
rotation_acc = defaultdict(list)
for (tid, c), values in variant_scores.items():
    t=by_id[tid]; pred=max(values,key=lambda k:np.mean(values[k]))
    rotation_acc[t['pair_id'],c].append(int(pred==t['options'][t['gold']]))
rotation_contrasts={}
for c in conditions:
    d=np.array([np.mean(rotation_acc[p,c])-np.mean(rotation_acc[p,'baseline']) for p in pairs])
    rotation_contrasts[c]={'pp':float(100*d.mean()),'paired_cluster_ci95_pp':(100*np.quantile(d[indices].mean(1),[.025,.975])).tolist()}
cross=[json.loads(s) for s in (OUT/'round143_qwen35_cross_task24').read_text().splitlines()]
cross_unique={(r['target_id'],r['source_id']) for r in cross}
same=sum(by_id[t]['pair_id']==by_id[s]['pair_id'] for t,s in cross_unique)
result={'dataset_records':len(tasks),'semantic_questions':len(groups),'all_variants_semantically_identical':equivalent,
        'round20_semantic_aggregation':results,'round20_rotation_accuracy_clustered':rotation_contrasts,
        'round19_same_semantic_source_pairs':same,'round19_total_source_target_pairs':len(cross_unique)}
(OUT/'round151_protocol_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
md=['# 第21轮 P0：历史协议审计与按原题重算','',
    '本报告重算既有真实模型输出，没有重新训练、量化或编辑权重。', '',
    f'数据集的 {len(tasks)} 条记录只有 {len(groups)} 道语义原题；每题四个版本只有选项顺序不同。逐组核验题干、选项集合、正确答案文本：全部一致。',
    '第20轮源集和目标集各有12道语义原题，而不是各48道独立任务。四次标签循环也不能增加独立样本量。','',
    '## 两个不同的统计目标','',
    '第一种：所有排列按答案文本对齐后平均分数，每道语义原题只作一次预测。','',
    '| 条件 | 答对原题 | 相对Baseline | 配对原题Bootstrap 95% CI (pp) |','|---|---:|---:|---|']
for c,r in results.items():
    e=r['vs_baseline']; lo,hi=e['paired_cluster_ci95_pp']
    md.append(f"| {c} | {r['semantic_correct']}/{len(pairs)} | {e['pp']:+.1f} pp | [{lo:+.1f}, {hi:+.1f}] |")
md += ['', '第二种：保留原报告对每个位置版本单独预测的正确率，按原题整簇重采样。它测量对位置版本的平均表现，不能称作独立题正确率。','',
       '| 条件 | 平均位置版本收益 | 按原题聚类95% CI (pp) |','|---|---:|---|']
for c,e in rotation_contrasts.items():
    lo,hi=e['paired_cluster_ci95_pp']; md.append(f"| {c} | {e['pp']:+.1f} pp | [{lo:+.1f}, {hi:+.1f}] |")
md += ['', '## 必须修正的解释','',
       f'- 第19轮的24个源目标记录中有{same}个实际来自同一道语义原题，只是选项重排；只有{len(cross_unique)-same}个跨原题。它不能作为纯粹的跨任务迁移失败实验。',
       '- 循环更换字母标签保留了答案文本的物理行序，不能消除模型偏好第一行等位置偏差。新实验应真正重排选项行，并按答案语义对齐。',
       '- 第149号100随机实验虽完成，但只使用shift-0版本；不能据其天花板成绩宣称随机与Skill等效。混合版本第150号没有结果文件，不计为完成。',
       '- 第148号脚本每个标签排列重新采随机向量；其random_index代表四个向量的组合，而不是跨排列固定的一条方向。需修正后再建立零分布。',
       '- 第20轮Random只匹配Full−Wrong的范数，没有匹配Full范数；现有数据不能回答Full是否优于严格等幅随机。',
       '- 本次Bootstrap仅反映12道受控原题上的抽样变动，不能覆盖任务设计偏差，也不是外部基准泛化证明。',
       '', '## 后续实验锁定顺序','',
       '先用真实模型验证同点捕获/注入、无操作回写一致性、候选单token评分与截断一致性；再在不重用旧测试结果的校准集锁定epsilon。随机方向按seed固定，所有条件使用epsilon乘目标状态范数，逐条落盘。新测试必须包含相关/无关任务和两个额外真实Skill。未完成这些检查前不扩大层位或改权重。','']
(ROOT/'ROUND151_PROTOCOL_AUDIT_2026-11-08.md').write_text('\n'.join(md),encoding='utf-8')
print(json.dumps(result,indent=2))
