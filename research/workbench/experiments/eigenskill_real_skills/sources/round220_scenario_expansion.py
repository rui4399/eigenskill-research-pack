"""Four authored public development contracts; no model inference."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-stable-priority': dict(domain='debugging', cluster='stable-priority-tie-order',
 task='Repair schedule(jobs). jobs is a list of (priority,label) pairs with integer priorities and arbitrary string labels. Return all labels ordered by descending priority, preserving original arrival order for ties, including duplicate labels. Do not mutate jobs. Empty input returns an empty list.',
 buggy='def schedule(jobs):\n    return [label for priority,label in sorted(jobs,reverse=True)]\n',
 gold='def schedule(jobs):\n    return [label for priority,label in sorted(jobs,key=lambda job:-job[0])]\n',
 mutant='def schedule(jobs):\n    return [label for priority,label in sorted(jobs,key=lambda job:job[0])]\n',
 tests='for jobs,want in [([],[]),([(2,"a"),(2,"z"),(3,"b"),(2,"a")],["b","a","z","a"]),([(-2,"x"),(0,"y"),(-2,"w")],["y","x","w"]),([(1,"z"),(1,"a")],["z","a"])]:\n    before=list(jobs)\n    assert solution.schedule(jobs)==want and jobs==before\n'),
 'verify-error-budget': dict(domain='verification', cluster='aggregate-error-budget-with-coverage',
 task='Repair acceptable(required,observations,limit_ppm). required is a set of service names; observations maps names to (errors,total) nonnegative integer counts with errors<=total. limit_ppm is an integer from 0 to 1000000. Return False if required is empty, any required service is absent, or any required total is zero. Otherwise accept iff pooled errors/pooled total <= limit_ppm/1000000. Ignore extra services. Use exact integer comparison, not unweighted averaging or rounded percentages. Preserve inputs.',
 buggy='def acceptable(required,observations,limit_ppm):\n    return bool(required) and all(s in observations and observations[s][1]>0 and observations[s][0]*1000000<=limit_ppm*observations[s][1] for s in required)\n',
 gold='def acceptable(required,observations,limit_ppm):\n    if not required or any(s not in observations or observations[s][1]==0 for s in required):return False\n    errors=sum(observations[s][0] for s in required)\n    total=sum(observations[s][1] for s in required)\n    return errors*1000000<=limit_ppm*total\n',
 mutant='def acceptable(required,observations,limit_ppm):\n    if not required or any(s not in observations or observations[s][1]==0 for s in required):return False\n    return sum(observations[s][0]/observations[s][1] for s in required)/len(required)<=limit_ppm/1000000\n',
 tests='for req,obs,limit,want in [(set(),{},0,False),({"a"},{},0,False),({"a"},{"a":(0,0)},0,False),({"a","b"},{"a":(1,1),"b":(0,999)},1000,True),({"a","b"},{"a":(1,1),"b":(0,999)},999,False),({"a"},{"a":(1,3),"extra":(0,100000)},333333,False),({"a"},{"a":(1,4)},250000,True),({"a"},{"a":(0,7)},0,True)]:\n    saved=dict(obs); names=set(req)\n    assert solution.acceptable(req,obs,limit)==want and obs==saved and req==names\n'),
 'property-cyclic-order-oracle': dict(domain='property', cluster='cyclic-rotation-equivalence-oracle',
 task='Repair is_rotation(before,after), a test oracle. Both inputs are integer lists. Return True exactly when after is a cyclic rotation of before by some number of positions. Preserve cyclic order and multiplicity; arbitrary permutations must fail. Two empty lists are rotations; unequal lengths fail. Preserve both inputs.',
 buggy='def is_rotation(before,after):\n    return sorted(before)==sorted(after)\n',
 gold='def is_rotation(before,after):\n    if len(before)!=len(after):return False\n    if not before:return True\n    return any(before[k:]+before[:k]==after for k in range(len(before)))\n',
 mutant='def is_rotation(before,after):\n    return len(before)==len(after) and set(before)==set(after)\n',
 tests='for a,b,want in [([],[],True),([],[1],False),([1,2,3,4],[3,4,1,2],True),([1,2,3,4],[1,3,2,4],False),([1,1,2],[1,2,2],False),([1,2,1,2],[2,1,2,1],True),([7],[7],True)]:\n    x=list(a); y=list(b)\n    assert solution.is_rotation(a,b)==want and a==x and b==y\n'),
 'mcp-subscription-lifecycle': dict(domain='mcp', cluster='local-resource-subscription-state-machine',
 task='Repair subscriptions(events). Each event is (kind,uri). Start inactive with no subscriptions. "initialize" activates with an empty set, including reinitialization; "close" deactivates and clears the set. "subscribe" adds uri only while active; "unsubscribe" removes it only while active and absent removal is harmless. Return a sorted list of subscribed URI strings after all events. Duplicate subscribe is idempotent. Ignore uri on initialize/close. Preserve events. These reset and inactive-operation rules define this local test adapter, not a universal MCP requirement.',
 buggy='def subscriptions(events):\n    current=set()\n    for kind,uri in events:\n        if kind=="subscribe":current.add(uri)\n        elif kind=="unsubscribe":current.discard(uri)\n    return sorted(current)\n',
 gold='def subscriptions(events):\n    active=False; current=set()\n    for kind,uri in events:\n        if kind=="initialize":active=True; current.clear()\n        elif kind=="close":active=False; current.clear()\n        elif active and kind=="subscribe":current.add(uri)\n        elif active and kind=="unsubscribe":current.discard(uri)\n    return sorted(current)\n',
 mutant='def subscriptions(events):\n    active=False; current=set()\n    for kind,uri in events:\n        if kind=="initialize":active=True\n        elif kind=="close":active=False; current.clear()\n        elif active and kind=="subscribe":current.add(uri)\n        elif active and kind=="unsubscribe":current.discard(uri)\n    return sorted(current)\n',
 tests='for events,want in [([],[]),([("subscribe","a")],[]),([("initialize",""),("subscribe","b"),("subscribe","a"),("subscribe","a")],["a","b"]),([("initialize",""),("subscribe","a"),("initialize","")],[]),([("initialize",""),("subscribe","a"),("close",""),("subscribe","b")],[]),([("initialize",""),("unsubscribe","a"),("subscribe","b"),("unsubscribe","b")],[])]:\n    before=list(events)\n    assert solution.subscriptions(events)==want and events==before\n')
}


def main():
    manifest=json.loads((ROOT/'data/round218_development_manifest.json').read_text())
    assert not set(CASES)&{t['task'] for t in manifest['tasks']}
    traces=[]
    for name,case in CASES.items():
        folder=ROOT/'data/round220_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':case['task']+'\n','solution.py':case['buggy'],'tests.py':test_source(case)}.items():
            path=folder/filename
            if path.exists():assert path.read_text()==content
            else:path.write_text(content)
        for variant in ('gold','buggy','mutant'):
            result=grade(case,case[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(authored_development_tasks=62,integrated_tasks=58,new_tasks=4,
        model_generations=0,independent_reviews=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        traces=traces,overlap_notes={
            'debug-stable-priority':'Compare existing stable-dedup, sort-oracle and LRU ordering; new task is not independence proof.',
            'verify-error-budget':'Compare weighted-batch-mean and relative-tolerance; pooled rates may share arithmetic backbone.',
            'property-cyclic-order-oracle':'Compare coordinate-rotation and permutation-inverse; same-family split protection pending review.',
            'mcp-subscription-lifecycle':'Compare progress routing and local state contracts; adapter lifecycle is not a universal MCP guarantee.'})
    out=ROOT/'outputs/round220_scenario_validation.json'
    assert not out.exists(),'Refuse overwrite'
    out.write_text(json.dumps(payload,indent=2)+'\n')
    report='''# R220：四个新增开发契约及正负控制

新增稳定优先级调度、汇总错误预算、循环序列测试判据、本地资源订阅状态机四题。全部为作者构造的公开开发任务，尚未模型推理，尚未独立适用性审核。开发任务已编写62，已集成预检仍58；不将新增标识当作独立语义场景。

实际运行12次隔离评分：4个参考解通过，4个缺陷解与4个变异解失败。复用冻结评分接口，没有修改正在运行的模型输入、输出提取器或评分器。控制只证明这些已选缺陷可被检出，不是穷尽正确性或测试充分性证明。

|任务|主要检出差异|
|---|---|
|debug-stable-priority|按优先级降序，平局按到达顺序，保留重复标签|
|verify-error-budget|覆盖要求、零分母、汇总计数精确比较，排除逐服务否决和不加权平均|
|property-cyclic-order-oracle|保留循环次序与重数，不能仅比较排序结果或集合|
|mcp-subscription-lifecycle|初始化重置、关闭清空、未激活忽略订阅；这是本地适配器契约|

全部契约要求保持输入。新增任务、参考实现与测试位于data/round220_development_projects，逐次执行记录位于outputs/round220_scenario_validation.json。它们尚未纳入完整输入预检或审核包。错误预算需与加权平均、循环判据需与旋转/排列等既有任务检查潜在同族；后续保守绑定并独立审核，禁止相近场景跨集合泄漏。
'''
    (ROOT/'ROUND220_SCENARIO_EXPANSION_2026-11-09.md').write_text(report,encoding='utf-8')
    print(json.dumps(dict(authored=62,integrated=58,executions=len(traces),gold_passed=4,negative_failed=8,model_generations=0)))


if __name__=='__main__':main()
