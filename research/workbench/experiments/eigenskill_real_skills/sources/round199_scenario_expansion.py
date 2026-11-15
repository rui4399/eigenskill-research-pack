"""Additional authored development components; no model outcomes or final data."""
import json
import hashlib
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-dependency-cycle': dict(domain='debugging',cluster='directed-dependency-cycle-detection',
 task='Repair has_cycle(graph). graph maps string nodes to lists of outgoing neighbor names; neighbors absent as keys have no outgoing edges. Return whether the directed graph contains a cycle, including self loops. Shared descendants are not cycles. Do not mutate graph.',
 buggy='def has_cycle(graph):\n    return any(node in edges for node,edges in graph.items())\n',
 gold='def has_cycle(graph):\n    active=set()\n    done=set()\n    def visit(node):\n        if node in active:\n            return True\n        if node in done:\n            return False\n        active.add(node)\n        if any(visit(n) for n in graph.get(node,[])):\n            return True\n        active.remove(node)\n        done.add(node)\n        return False\n    return any(visit(n) for n in graph)\n',
 mutant='def has_cycle(graph):\n    seen=set()\n    def visit(node):\n        if node in seen:\n            return True\n        seen.add(node)\n        return any(visit(n) for n in graph.get(node,[]))\n    return any(visit(n) for n in graph)\n',
 tests="for g,w in [({},False),({'a':['a']},True),({'a':['b'],'b':['a']},True),({'a':['c'],'b':['c']},False),({'a':['b','c'],'b':['c']},False),({'a':['missing']},False),({'a':[],'b':['c'],'c':['b']},True)]:\n    before=repr(g)\n    assert solution.has_cycle(g) is w\n    assert repr(g)==before\n"),
 'verify-suite-set-identity': dict(domain='verification',cluster='suite-membership-exact-evidence-set',
 task='Repair complete(expected,receipts). expected is a set of required test names. receipts is a list of (name,status) pairs. Return True exactly when every expected name has at least one receipt and every receipt for any expected name is passed. Unexpected names are ignored; duplicate passes do not cover a missing name; any failed or pending required receipt invalidates completion. Empty expected is complete.',
 buggy='def complete(expected,receipts):\n    return sum(status=="passed" for name,status in receipts)>=len(expected)\n',
 gold='def complete(expected,receipts):\n    seen=set()\n    for name,status in receipts:\n        if name in expected:\n            if status!="passed":\n                return False\n            seen.add(name)\n    return seen==expected\n',
 mutant='def complete(expected,receipts):\n    return {name for name,status in receipts if status=="passed"}>=expected\n',
 tests="for e,r,w in [(set(),[],True),({'a'},[('a','passed')],True),({'a','b'},[('a','passed'),('a','passed')],False),({'a'},[('a','failed'),('a','passed')],False),({'a'},[('a','passed'),('a','pending')],False),({'a'},[('z','failed'),('a','passed')],True),({'a'},[],False)]:\n    assert solution.complete(e,r) is w\n"),
 'property-matrix-transpose': dict(domain='property',cluster='rectangular-matrix-transpose-involution',
 task='Repair transpose(matrix). Input is a nonempty rectangular list of nonempty row lists. Return a fresh list of column lists, without mutating input or aliasing its rows. Require transpose(transpose(matrix))==matrix, including nonsquare matrices and duplicates.',
 buggy='def transpose(matrix):\n    return [list(row) for row in matrix]\n',
 gold='def transpose(matrix):\n    return [[row[j] for row in matrix] for j in range(len(matrix[0]))]\n',
 mutant='def transpose(matrix):\n    return [[row[j] for row in matrix] for j in range(len(matrix))]\n',
 tests="for m in [[[1]],[[1,2,3],[4,5,6]],[[1],[2],[3]],[[0,0],[0,0]],[[1,2]]]:\n    before=[r[:] for r in m]\n    t=solution.transpose(m)\n    assert t==[list(col) for col in zip(*m)]\n    assert solution.transpose(t)==m\n    assert m==before\n    t[0][0]='changed'\n    assert m==before\n"),
 'mcp-request-id-type': dict(domain='mcp',cluster='jsonrpc-request-id-exact-type-validation',
 task='Repair valid_request(value). Accept dicts with jsonrpc="2.0" and method a nonempty string. params, if present, must be a list or dict. id may be absent (notification); if present it must be None, a string, or exact type int (not bool, float, list, or dict). Extra keys are allowed. Do not mutate input.',
 buggy='def valid_request(value):\n    return isinstance(value,dict) and value.get("jsonrpc")=="2.0" and isinstance(value.get("method"),str)\n',
 gold='def valid_request(value):\n    if not isinstance(value,dict) or value.get("jsonrpc")!="2.0" or not isinstance(value.get("method"),str) or not value["method"]:\n        return False\n    if "params" in value and not isinstance(value["params"],(list,dict)):\n        return False\n    return "id" not in value or value["id"] is None or type(value["id"]) in (str,int)\n',
 mutant='def valid_request(value):\n    if not isinstance(value,dict) or value.get("jsonrpc")!="2.0" or not isinstance(value.get("method"),str) or not value["method"]:\n        return False\n    if "params" in value and not isinstance(value["params"],(list,dict)):\n        return False\n    return "id" not in value or value["id"] is None or isinstance(value["id"],(str,int))\n',
 tests="base={'jsonrpc':'2.0','method':'tools/list'}\nfor v,w in [(base,True),(dict(base,id=None),True),(dict(base,id=0,params=[]),True),(dict(base,id='',params={}),True),(dict(base,id=True),False),(dict(base,id=1.0),False),(dict(base,id=[]),False),(dict(base,params=None),False),(dict(base,method=''),False),(None,False)]:\n    before=repr(v)\n    assert solution.valid_request(v) is w\n    assert repr(v)==before\n")
}

def main():
    traces=[]
    for name,case in CASES.items():
        folder=ROOT/'data/round199_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':case['task']+'\n','solution.py':case['buggy'],'tests.py':test_source(case)}.items():
            path=folder/filename
            if path.exists():
                assert path.read_text()==content
            else:
                path.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(case,case[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(new_scenes=4,model_generations=0,independent_review=0,
                 implemented=dict(development=38,calibration=0,final=0),traces=traces,
                 runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (ROOT/'outputs/round199_scenario_validation.json').write_text(json.dumps(payload,indent=2)+'\n')
    (ROOT/'ROUND199_SCENARIO_EXPANSION_2026-11-09.md').write_text(
        '# R199：新增四个可执行开发组件\n\n有向依赖环检测、测试集合证据一致性、矩阵转置不变性、JSON-RPC请求ID类型四个作者开发场景。每题参考解通过、缺陷与针对性mutant失败，共12次隔离验收。\n\n累计开发38/96；校准0/64、最终0/256。新四题尚未加入统一清单，尚无模型生成和独立相关性审核；不能作为Skill收益证据。作者簇命名不是独立语义去重认证。保持运行中的R191输入与评分不变。\n')
    print(json.dumps(dict(new_scenes=4,validation_executions=len(traces),passed=True)))

if __name__=='__main__':
    main()
