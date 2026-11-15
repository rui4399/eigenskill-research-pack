"""Read-only development coverage and review-gate audit; no inference."""
import collections
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT
from round188_control_preflight import freeze

def main():
    paths={
        'manifest':ROOT/'data/round221_development_manifest.json',
        'families':ROOT/'data/round221_candidate_scenario_families.json',
        'review':ROOT/'data/round221_relation_review/review_packet.json',
        'preflight':ROOT/'outputs/round221_expanded_preflight.json'}
    data={k:json.loads(p.read_text()) for k,p in paths.items()}
    hashes={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}
    tasks=data['manifest']['tasks']; names={t['task'] for t in tasks}
    mapping={a['task']:a['candidate_family'] for a in data['families']['assignments']}
    assert len(tasks)==len(names)==len(mapping)==62 and set(mapping)==names
    assert data['families']['source_sha256']==hashes['manifest']
    assert data['preflight']['manifest_sha256']==hashes['manifest']
    assert data['preflight']['records']==3100
    assert all(t['split']=='development' for t in tasks)
    rows=data['review']['rows']
    assert len(rows)==248 and {r['task'] for r in rows}==names
    assert all(r['status']=='pending' and r['reviewer_id'] is None for r in rows)
    grouped=collections.defaultdict(list)
    domain={t['task']:t['domain'] for t in tasks}
    for n,f in mapping.items():grouped[f].append(n)
    coverage=[]
    for d in sorted(set(domain.values())):
        ns=[n for n in names if domain[n]==d]
        fs={mapping[n] for n in ns}
        coverage.append(dict(author_domain=d,tasks=len(ns),candidate_families=len(fs),
            raw_task_gap_to_24=max(0,24-len(ns)),candidate_family_gap_to_24=max(0,24-len(fs))))
    overlap=[dict(family=f,tasks=sorted(ns),author_domains=sorted({domain[n] for n in ns}))
             for f,ns in sorted(grouped.items()) if len(ns)>1]
    result=dict(scope='Author grouping coverage only; no evidence of semantic independence or applicability',
        source_sha256=hashes,tasks=62,candidate_families=len(grouped),coverage=coverage,
        multi_task_families=overlap,cross_domain_families=[g for g in overlap if len(g['author_domains'])>1],
        raw_task_gap_to_96=96-len(tasks),candidate_family_gap_to_96=96-len(grouped),
        independent_reviews=0,pending_pairs=248,calibration_tasks=0,final_tasks=0,model_generations=0)
    freeze(ROOT/'outputs/round222_coverage_audit.json',result)
    report='# R222：开发覆盖缺口与场景族审计\n\n'
    report+='只读核验R221任务、候选家族、关系审核包与输入预检的哈希绑定及覆盖；没有模型推理，没有独立审核或适用性标签推断。\n\n'
    report+='|作者领域|任务数|候选族数|距24题的题数缺口|距24候选族的缺口|\n|---|---:|---:|---:|---:|\n'
    for r in coverage:report+='|'+ '|'.join(str(r[k]) for k in ['author_domain','tasks','candidate_families','raw_task_gap_to_24','candidate_family_gap_to_24'])+'|\n'
    report+='\n当前62题、50候选族。仅按题数距96题还缺34；若按现有保守族映射要求96个不同族，则还缺46个候选族。两者都不是独立场景验收结果：候选族可能继续合并，已有任务也可能未通过独立审核。跨领域同族不能在总数中重复计数；作者领域不能代替Relevant/Irrelevant/Conflicting标签。\n\n'
    report+='## 跨领域同族\n\n'
    for g in result['cross_domain_families']:report+='- '+g['family']+'：'+', '.join(g['tasks'])+'。\n'
    report+='\n所有同族保持同一划分；这些公开开发题不能转为未见校准或最终测试。248组关系仍待独立审查。校准0/64、最终0/256。下一批补充应优先不同操作契约及新场景，先做正负控制，再检查同族、输入完整性和独立适用性，不能用补满题数替代语义验收。\n'
    (ROOT/'ROUND222_COVERAGE_AUDIT_2026-11-09.md').write_text(report,encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
