"""Four authored development contracts; execute the frozen grader, no inference."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
    'debug-saturating-counter': dict(
        domain='debugging', cluster='ordered-clamp-state-transitions',
        task='Repair counter(start,deltas,limit). limit is a nonnegative integer; start is an integer from 0 to limit; deltas is a list of integers. Apply deltas in order. After EACH addition clamp the running value into [0,limit]. Return the final value. Do not clamp only the final sum. Preserve deltas.',
        buggy='def counter(start,deltas,limit):\n    return min(limit,max(0,start+sum(deltas)))\n',
        gold='def counter(start,deltas,limit):\n    for d in deltas:\n        start=min(limit,max(0,start+d))\n    return start\n',
        mutant='def counter(start,deltas,limit):\n    for d in deltas:\n        start=max(0,start+d)\n    return min(limit,start)\n',
        tests='from itertools import product\nfor limit in range(4):\n    for start in range(limit+1):\n        for n in range(4):\n            for seq in product(range(-4,5),repeat=n):\n                ds=list(seq); saved=list(ds); expected=start\n                for d in ds:\n                    expected+=d\n                    if expected<0: expected=0\n                    if expected>limit: expected=limit\n                assert solution.counter(start,ds,limit)==expected\n                assert ds==saved\n'),
    'verify-continuous-coverage': dict(
        domain='verification', cluster='evidence-union-contiguous-time-coverage',
        task='Repair covered(start,end,intervals). start and end are integers with start<=end. intervals is an unordered list of pairs (lo,hi) of integers with lo<=hi. Each pair certifies the half-open interval [lo,hi). Return True iff their UNION covers every point of [start,end), without gaps. Overlaps count once and adjoining intervals can join. Empty target is covered. Evidence outside the target is allowed. Preserve intervals.',
        buggy='def covered(start,end,intervals):\n    return sum(b-a for a,b in intervals)>=end-start\n',
        gold='def covered(start,end,intervals):\n    reach=start\n    for lo,hi in sorted(intervals):\n        if reach>=end: return True\n        if hi<=reach: continue\n        if lo>reach: return False\n        reach=hi\n    return reach>=end\n',
        mutant='def covered(start,end,intervals):\n    if start==end: return True\n    return any(lo<=start and hi>=end for lo,hi in intervals)\n',
        tests='from itertools import product\nsegments=[(a,b) for a in range(-1,4) for b in range(a,4)]\nfor start,end in [(0,0),(0,1),(0,3),(1,3)]:\n    for n in range(3):\n        for seq in product(segments,repeat=n):\n            evidence=list(seq); saved=list(evidence)\n            expected=all(any(a<=k and b>=k+1 for a,b in evidence) for k in range(start,end))\n            assert solution.covered(start,end,evidence) is expected\n            assert evidence==saved\nassert solution.covered(0,3,[(2,3),(0,1),(1,2)]) is True\nassert solution.covered(0,3,[(0,1),(0,1),(2,3)]) is False\n'),
    'property-lower-bound-oracle': dict(
        domain='property', cluster='partition-point-universal-index-properties',
        task='Repair valid_index(values,target,index). values is a sorted nondecreasing list of integers, target and index are integers. Return True iff index is a valid lower-bound insertion point: 0<=index<=len(values), EVERY element before index is strictly less than target, and EVERY element from index onward is >=target. Check all these conditions even if values is empty or has duplicates. Preserve values. This is an oracle validating a proposed index, not an implementation of binary search.',
        buggy='def valid_index(values,target,index):\n    return 0<=index<=len(values) and (index==len(values) or values[index]>=target)\n',
        gold='def valid_index(values,target,index):\n    return 0<=index<=len(values) and all(x<target for x in values[:index]) and all(x>=target for x in values[index:])\n',
        mutant='def valid_index(values,target,index):\n    return 0<=index<=len(values) and all(x<=target for x in values[:index]) and all(x>=target for x in values[index:])\n',
        tests='from itertools import combinations_with_replacement\nfor n in range(5):\n    for seq in combinations_with_replacement(range(-2,3),n):\n        values=list(seq); saved=list(values)\n        for target in range(-3,4):\n            expected_index=sum(x<target for x in values)\n            for index in range(-1,n+2):\n                assert solution.valid_index(values,target,index) is (index==expected_index)\n                assert values==saved\n'),
    'mcp-capability-intersection': dict(
        domain='mcp', cluster='local-capability-negotiation-mutual-feature-intersection',
        task='Repair negotiate(local,remote). This LOCAL adapter receives two dictionaries mapping feature names (strings) to sets of version strings. Return a NEW dict containing only feature names present on BOTH sides with a nonempty intersection of supported versions; each value is that intersection as a fresh set. Omit features with empty intersections. Preserve both inputs, and mutating the result must not mutate either input. This is a local contract probe, not an MCP protocol conformance test.',
        buggy='def negotiate(local,remote):\n    return {k:local[k]|remote.get(k,set()) for k in local}\n',
        gold='def negotiate(local,remote):\n    return {k:local[k]&remote[k] for k in local if k in remote and local[k]&remote[k]}\n',
        mutant='def negotiate(local,remote):\n    return {k:local[k]&remote[k] for k in local if k in remote}\n',
        tests='from itertools import product\nchoices=[None,set(),{"v1"},{"v2"},{"v1","v2"}]\nfor spec in product(range(len(choices)),repeat=4):\n    local={k:set(choices[i]) for k,i in zip(["a","b"],spec[:2]) if choices[i] is not None}\n    remote={k:set(choices[i]) for k,i in zip(["a","b"],spec[2:]) if choices[i] is not None}\n    saved=({k:set(v) for k,v in local.items()},{k:set(v) for k,v in remote.items()})\n    expected={}\n    for k in ["a","b"]:\n        versions={v for v in ["v1","v2"] if v in local.get(k,set()) and v in remote.get(k,set())}\n        if versions: expected[k]=versions\n    result=solution.negotiate(local,remote)\n    assert result==expected\n    for versions in result.values(): versions.add("new")\n    assert (local,remote)==saved\n'),
}


def main():
    previous=json.loads((ROOT/'data/round238_development_manifest.json').read_text())
    assert len(previous['tasks'])==74
    assert not set(CASES)&{t['task'] for t in previous['tasks']}
    out=ROOT/'outputs/round242_scenario_validation.json'
    report=ROOT/'ROUND242_SCENARIO_EXPANSION_2026-11-09.md'
    assert not out.exists() and not report.exists()
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round242_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            (folder/filename).write_text(content)
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    overlaps=[
        'Ordered clamping overlaps prefix-quota, bounded-queue and arithmetic boundary scenarios; independent status pending.',
        'Interval coverage overlaps interval-union and evidence-sequence; do not count as independent without family review.',
        'Lower-bound oracle overlaps existing sort and partition oracles; candidate family pending review.',
        'Capability intersection overlaps schema-required and set-identity checks; local helper only, not MCP conformance.',
    ]
    payload=dict(authored_tasks=78,integrated_tasks=74,model_generations=0,independent_reviews=0,
        traces=traces,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),overlap_review=overlaps)
    out.write_text(json.dumps(payload,indent=2)+'\n')
    lines=['# R242：四项开发契约与穷举小输入验收','',
        '实际执行冻结评分器12次：4项参考修复通过，4项原始缺陷及4项定向错误修复失败。无模型生成。','',
        '|任务|契约|','|---|---|']
    lines += ['|'+name+'|'+c['cluster']+'|' for name,c in CASES.items()]
    lines += ['','四题使用有限小输入穷举，并检查输入保持；能力协商额外检查结果集合与输入不共享可变状态。',
        '这不证明覆盖任意输入，也不是独立外部基准。作者开发题累计78，当前集成清单仍74；新增4题尚未推理、独立审核或完整输入预检。',
        '目标仍为96个独立开发场景，不能用78作者任务数替代独立性认证。校准与最终测试集未动。','',
        '## 场景重叠待审查','']+['- '+s for s in overlaps]
    report.write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(authored_tasks=78,integrated_tasks=74,executions=12,gold_passed=4,negative_failed=8,model_generations=0)))


if __name__=='__main__':main()
