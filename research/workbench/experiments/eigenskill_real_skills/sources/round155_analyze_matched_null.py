import json
from pathlib import Path
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'outputs/round154_matched_null.jsonl'
rows=[json.loads(x) for x in path.read_text().splitlines()]
meta=json.loads(path.with_suffix('.meta.json').read_text())
by=defaultdict(list)
for r in rows: by[(r['pair_id'],r['condition'],r.get('random_index'))].append(r)
pairs=meta['test_pairs']; rng=np.random.default_rng(15420261108)
def accuracy_matrix(condition,random_index=None):
    return np.array([[x['correct'] for x in sorted(by[(p,condition,random_index)],key=lambda z:z['rotation'])] for p in pairs],float)
mat={c:accuracy_matrix(c) for c in ('baseline','full','wrong','specific')}
random=np.stack([accuracy_matrix('random',i) for i in range(meta['random_count'])])
base=mat['baseline']; gains={c:float((m-base).mean()) for c,m in mat.items()}
rg=(random-base).mean((1,2))
idx=rng.integers(0,len(pairs),(20000,len(pairs)))
def ci(d):
    # d is one scalar per semantic question, averaged across row rotations.
    return (100*np.quantile(d[idx].mean(1),[.025,.975])).tolist()
contrasts={}
for label,d in [('full-minus-wrong',(mat['full']-mat['wrong']).mean(1)),('full-minus-specific',(mat['full']-mat['specific']).mean(1)),('full-minus-random-mean',(mat['full']-random.mean(0)).mean(1))]:
    contrasts[label]={'pp':float(100*d.mean()),'paired_cluster_ci95_pp':ci(d)}
random_mean=float(rg.mean())
result={'semantic_test_questions':len(pairs),'row_rotations_per_question':4,'calibration':meta['calibration'],'locked_epsilon':meta['locked_epsilon'],'raw_direction_norms':meta['raw_norms'],'condition_accuracy':{c:float(m.mean()) for c,m in mat.items()},'condition_gain_pp':{c:100*v for c,v in gains.items()},'random_gain_pp':{'mean':100*random_mean,'sd':float(100*rg.std()),'quantiles_2_5_50_97_5':(100*np.quantile(rg,[.025,.5,.975])).tolist()},'full_random_percentile':float((rg<gains['full']).mean()),'random_at_least_full':int((rg>=gains['full']).sum()),'paired_contrasts':contrasts,'test_pair_ids':pairs,'rows':len(rows)}
(ROOT/'outputs/round155_matched_null_analysis.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
md=['# 下一轮：真实选项轮换与等幅随机零分布','',
    '本轮使用本地Qwen3.5-0.8B BF16、真实systematic-debugging与verification-before-completion Skill。模型未量化、未训练、未编辑权重。',
    '', '## 实验边界','',
    f'来源为既有24道受控语义原题；前12道提取方向，接着4道校准epsilon，最后8道测试。每道测试题真实轮换选项行四次。由于这些原题已用于历史分析，本轮是探索性重测，不能称为全新独立确认。',
    f'测试集共{len(pairs)}道独立语义原题、{len(pairs)*4}个位置版本。随机方向100条，以固定种子生成；同一条方向跨所有测试题和选项轮换保持不变。',
    '', '## 校准与幅度','',
    f"锁定epsilon={meta['locked_epsilon']}，校准网格={list(meta['calibration'])}。每个条件注入范数为epsilon乘该目标状态范数。原始差分范数：Full={meta['raw_norms']['full']:.4f}、Wrong={meta['raw_norms']['wrong']:.4f}、Specific={meta['raw_norms']['specific']:.4f}。",'',
    '## 测试结果','',
    '| 条件 | 位置版本平均正确率 | 相对基线 |','|---|---:|---:|']
for c in ('baseline','full','wrong','specific'):
    md.append(f"| {c} | {result['condition_accuracy'][c]*100:.1f}% | {result['condition_gain_pp'][c]:+.1f} pp |")
md += [f"| Random 100条方向的均值 | {(base.mean()+random_mean)*100:.1f}% | {random_mean*100:+.1f} pp |",'',
       f"随机增益分布：均值{random_mean*100:+.1f} pp、标准差{rg.std()*100:.1f} pp；2.5%、50%、97.5%分位为{[float(round(x,1)) for x in 100*np.quantile(rg,[.025,.5,.975])]} pp。100条中有{result['random_at_least_full']}条增益达到或超过Full。",'',
       '以语义原题为整簇重采样单位的配对差：','']
for label,v in contrasts.items():
    lo,hi=v['paired_cluster_ci95_pp'];md.append(f"- {label}: {v['pp']:+.1f} pp，95% CI [{lo:+.1f}, {hi:+.1f}] pp。")
md += ['', '逐原题结果（每格为四种选项行序中的答对数）：','',
       '| 原题 | Baseline | Full | Wrong | Specific |','|---|---:|---:|---:|---:|']
for i,p in enumerate(pairs):
    md.append(f"| {p} | {int(mat['baseline'][i].sum())}/4 | {int(mat['full'][i].sum())}/4 | {int(mat['wrong'][i].sum())}/4 | {int(mat['specific'][i].sum())}/4 |")
md += ['', '## 解释限制','',
       '这里的正确率是对选项物理行序取平均的任务表现；8道原题不足以支持稳定机制结论。随机方向分布来自固定模型和固定测试题上的向量抽样，不是跨任务总体不确定性。校准采用Full的任务正确率，检验Full优于Random仍需真正新题复验。',
       '本轮尚未测试两个额外Skill、相关/无关选择性，也未记录下游模块输出扰动。不能宣称Skill特异机制或权重可编辑性。','']
(ROOT/'ROUND155_MATCHED_RANDOM_NULL_2026-11-08.md').write_text('\n'.join(md),encoding='utf-8')
print(json.dumps(result,indent=2))
