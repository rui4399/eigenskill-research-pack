import json
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs'; A='systematic-debugging';B='verification-before-completion'
rows=[json.loads(x) for x in (OUT/'round156_cross_skill_pilot.jsonl').read_text().splitlines()]
meta=json.loads((OUT/'round156_cross_skill_pilot.meta.json').read_text())
by=defaultdict(list)
for r in rows:by[(r['task_skill'],r['group'],r['condition'],r.get('random_index'))].append(r['correct'])
groups={s:meta['groups'][s]['test'] for s in (A,B)}
def vec(skill,condition,ri=None):return np.array([np.mean(by[skill,g,condition,ri]) for g in groups[skill]])
matrix={s:{c:float(vec(s,c).mean()) for c in ('baseline',A,B,'common')} for s in (A,B)}
rand=np.array([[vec(s,'random',i).mean() for s in (A,B)] for i in range(100)])
da=vec(A,A)-vec(A,B);db=vec(B,A)-vec(B,B)
interaction=float(da.mean()-db.mean())
rng=np.random.default_rng(15720261108)
boot=np.array([da[rng.integers(0,len(da),len(da))].mean()-db[rng.integers(0,len(db),len(db))].mean() for _ in range(20000)])
result={'group_counts':{s:len(groups[s]) for s in (A,B)},'task_counts':meta['test_counts'],'locked_epsilon':meta['locked_epsilon'],'calibration':meta['calibration'],'accuracy_matrix':matrix,'gain_over_baseline':{s:{c:matrix[s][c]-matrix[s]['baseline'] for c in (A,B,'common')} for s in (A,B)},'random_mean_accuracy':{s:float(rand[:,i].mean()) for i,s in enumerate((A,B))},'interaction':interaction,'interaction_cluster_bootstrap_ci95':np.quantile(boot,[.025,.975]).tolist(),'per_group_A_minus_B':{A:dict(zip(groups[A],da.tolist())),B:dict(zip(groups[B],db.tolist()))},'random_count':100,'total_rows':len(rows)}
(OUT/'round157_cross_skill_analysis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
md=['# 第22轮：跨Skill选择性激活探索实验','',
    '本轮本地运行Qwen3.5-0.8B BF16；真实systematic-debugging与verification-before-completion Skill。无量化、训练或权重修改。',
    '', '## 设计与样本','',
    '按场景簇分离源、校准、测试；每条原题真实轮换四种选项物理行序。固定第23个block输出的末端提示状态，所有方向按锁定epsilon乘目标状态范数等幅注入。',
    f"Debugging测试{meta['test_counts'][A]}条实例、{len(groups[A])}个场景簇；Verification测试{meta['test_counts'][B]}条实例、{len(groups[B])}个场景簇。每簇3条近似实例，不可把12或15条实例、四种位置版本当作完全独立任务。",'',
    '源题、测试题均来自既有内部题库，该题库用于过历史研究。这是探索性复测，不是全新外部独立确认。',
    f"校准网格 {meta['calibration']}，锁定epsilon={meta['locked_epsilon']}。",'',
    '## 行为矩阵','',
    '| 注入方向 | Debugging任务平均正确率 | Verification任务平均正确率 |','|---|---:|---:|']
for c in ('baseline',A,B,'common'):
    md.append(f"| {c} | {matrix[A][c]*100:.1f}% | {matrix[B][c]*100:.1f}% |")
md.append(f"| 100随机方向均值 | {rand[:,0].mean()*100:.1f}% | {rand[:,1].mean()*100:.1f}% |")
md += ['', f"交叉选择性交互 I = (A方向−B方向，在A任务) − (A方向−B方向，在B任务) = {interaction*100:+.1f} pp；按场景簇重采样的95%区间 [{np.quantile(boot,.025)*100:+.1f},{np.quantile(boot,.975)*100:+.1f}] pp。",'',
       '每个方向相对基线的绝对增益：','']
for s in (A,B):md.append(f"- {s}任务：A {result['gain_over_baseline'][s][A]*100:+.1f} pp，B {result['gain_over_baseline'][s][B]*100:+.1f} pp，shared {result['gain_over_baseline'][s]['common']*100:+.1f} pp。")
md += ['', '## 限制','',
       '交互指标与绝对收益须共同解释。少量场景簇造成宽区间；题库内部构造、四选一评分和同簇近似实例限制泛化。随机向量不是最强语义对照，另一真实Skill方向才是核心对照。本轮没有客观无选项任务，也没有达到每类32道独立测试原题的目标，因此任何正值均不能称为确认性Skill特异证据。','',
       '## 逐场景A方向减B方向（pp）','',
       '| 任务Skill | 场景簇 | A−B |','|---|---|---:|']
for s in (A,B):
    for g,d in result['per_group_A_minus_B'][s].items():md.append(f'| {s} | {g} | {100*d:+.1f} |')
(ROOT/'ROUND157_CROSS_SKILL_SELECTIVITY_2026-11-08.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
