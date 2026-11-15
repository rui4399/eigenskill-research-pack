"""Additional requirement-targeted mutation checks, without rewriting frozen fixtures."""
import hashlib
import json
from round242_scenario_expansion import CASES
from round171_real_projects import ROOT
from round179_project_repair import grade

MUTATIONS={
 'debug-saturating-counter':[
  ('ordered_updates', 'def counter(start,deltas,limit):\n    for d in sorted(deltas):\n        start=min(limit,max(0,start+d))\n    return start\n'),
  ('input_preservation', 'def counter(start,deltas,limit):\n    while deltas:\n        start=min(limit,max(0,start+deltas.pop(0)))\n    return start\n')],
 'verify-continuous-coverage':[
  ('adjoining_intervals', 'def covered(start,end,intervals):\n    reach=start\n    for lo,hi in sorted(intervals):\n        if reach>=end: return True\n        if hi<=reach: continue\n        if lo>=reach: return False\n        reach=hi\n    return reach>=end\n'),
  ('input_preservation', 'def covered(start,end,intervals):\n    intervals.sort()\n    reach=start\n    for lo,hi in intervals:\n        if reach>=end: return True\n        if hi<=reach: continue\n        if lo>reach: return False\n        reach=hi\n    return reach>=end\n')],
 'property-lower-bound-oracle':[
  ('empty_bounds', 'def valid_index(values,target,index):\n    return all(x<target for x in values[:index]) and all(x>=target for x in values[index:])\n'),
  ('duplicate_boundary', 'def valid_index(values,target,index):\n    return 0<=index<=len(values) and all(x<=target for x in values[:index]) and all(x>target for x in values[index:])\n')],
 'mcp-capability-intersection':[
  ('fresh_result_sets', 'def negotiate(local,remote):\n    return {k:local[k] for k in local if k in remote and local[k]==remote[k] and local[k]}\n'),
  ('preserve_inputs', 'def negotiate(local,remote):\n    result={}\n    for k in local:\n        if k in remote:\n            local[k].intersection_update(remote[k])\n            if local[k]: result[k]=set(local[k])\n    return result\n')],
}

def main():
    files=[ROOT/'data/round243_development_manifest.json']
    for name in CASES:
        files += list((ROOT/'data/round242_development_projects'/name).iterdir())
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    traces=[]
    for name,mutations in MUTATIONS.items():
        for requirement,source,expected in [('reference',CASES[name]['gold'],True)]+[(r,s,False) for r,s in mutations]:
            result=grade(CASES[name],source)
            success=result['exit_code']==0
            assert success==expected,(name,requirement,result)
            traces.append(dict(task=name,requirement=requirement,source=source,expected_success=expected,
                actual_success=success,result=result))
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items())
    out=ROOT/'outputs/round246_acceptance_mutations.json'
    report=ROOT/'ROUND246_ACCEPTANCE_MUTATIONS_2026-11-09.md'
    assert not out.exists() and not report.exists()
    out.write_text(json.dumps(dict(scope='author development requirement-targeted mutation checks',
        model_generations=0,independent_review=False,unchanged_files_sha256=before,trials=traces),indent=2)+'\n')
    lines=['# R246：新增开发任务的需求定向变异验收','',
      '实际调用冻结评分器12次，4个参考实现通过，8个额外定向错误实现被拒绝。没有模型生成、没有修改历史分数或任务文件。',
      '这是作者编写的需求—负对照检查，不是独立审核，也不证明验收完整。','',
      '|任务|针对的需求|参考实现|额外错误实现|','|---|---|---|---|']
    for name,mutations in MUTATIONS.items():
        for requirement,_ in mutations:
            lines.append(f'|{name}|{requirement}|通过|被拒绝|')
    lines += ['',
      '能力协商的 fresh_result_sets 负对照同时包含过度限制相交条件，因此其失败不能单独归因为共享集合；必须读取具体失败位置。该任务仍仅是本地集合契约，不是 MCP 协议一致性。',
      '保留当前78题集成清单和原任务目录，逐文件SHA在运行前后相同。校准与最终测试未动；不将12次执行计作12个独立场景。',
      '后续应对全部开发任务建立同类显式需求映射，并由实际独立审核者检查适用性和场景族；不能凭这些作者检查宣称已完成96个独立开发场景。',
      '执行明细、错误栈、负对照源码和历史文件SHA见 outputs/round246_acceptance_mutations.json。']
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(executions=len(traces),reference_passed=4,additional_mutants_rejected=8,
        model_generations=0,historical_files_unchanged=True)))

if __name__=='__main__':main()
