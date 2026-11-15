"""New development contracts; actual grader validation, no model inference."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-equivalence-closure': dict(domain='debugging', cluster='undirected-equivalence-transitive-closure',
 task='Repair connected(edges,a,b). edges is a list of pairs of strings representing undirected links. Return whether a and b are connected by zero or more links. Every string is connected to itself, even absent from edges. Cycles must terminate. Preserve edges.',
 buggy='def connected(edges,a,b):\n    return a==b or (a,b) in edges or (b,a) in edges\n',
 gold='def connected(edges,a,b):\n    seen={a}\n    stack=[a]\n    while stack:\n        x=stack.pop()\n        for u,v in edges:\n            y=v if u==x else u if v==x else None\n            if y is not None and y not in seen:\n                seen.add(y)\n                stack.append(y)\n    return b in seen\n',
 mutant='def connected(edges,a,b):\n    seen={a}\n    for u,v in edges:\n        if u in seen: seen.add(v)\n    return b in seen\n',
 tests='edges=[("b","c"),("a","b"),("c","g"),("g","a"),("d","e")]\nsaved=list(edges)\nfor a in ["a","b","c","g","d","e","z"]:\n    for b in ["a","b","c","g","d","e","z"]:\n        expected=a==b or ({a,b}<={"a","b","c","g"}) or ({a,b}<={"d","e"})\n        assert solution.connected(edges,a,b) is expected\nassert solution.connected([],"z","z") is True\nassert solution.connected([],"z","q") is False\nassert edges==saved\n'),
 'verify-revoked-signers': dict(domain='verification',cluster='trusted-distinct-nonrevoked-attestation',
 task='Repair approved(signatures,trusted,revoked,threshold). signatures is a list of signer-name strings; trusted and revoked are sets of names; threshold is a positive integer. Return True iff at least threshold distinct trusted signers appear in signatures and are not revoked. Repeated signatures count once. Revocation overrides trust. Preserve every input.',
 buggy='def approved(signatures,trusted,revoked,threshold):\n    return sum(s in trusted for s in signatures)>=threshold\n',
 gold='def approved(signatures,trusted,revoked,threshold):\n    return len(set(signatures).intersection(trusted).difference(revoked))>=threshold\n',
 mutant='def approved(signatures,trusted,revoked,threshold):\n    return len(set(signatures).intersection(trusted))>=threshold\n',
 tests='cases=[(["a","a"],{"a"},set(),2,False),(["a","b"],{"a","b"},{"b"},2,False),(["a","x","b"],{"a","b"},set(),2,True),([],set(),set(),1,False),(["a"],{"a"},{"a"},1,False),(["x","a"],{"a"},{"x"},1,True)]\nfor s,t,r,k,expected in cases:\n    saved=(list(s),set(t),set(r))\n    assert solution.approved(s,t,r,k) is expected\n    assert (s,t,r)==saved\n'),
 'property-comparator-order': dict(domain='property',cluster='finite-comparator-total-order-laws',
 task='Repair valid_order(values,compare). values is a list of distinct integers. compare is a pure callable returning exactly -1, 0, or 1 for ordered pairs in values. Return True iff on this finite set compare(x,x)=0, unequal values never compare as zero, compare(x,y)=-compare(y,x), and strict comparison is transitive: if compare(x,y)<0 and compare(y,z)<0 then compare(x,z)<0. Empty and singleton inputs are allowed. Do not require natural numeric ordering. Preserve values.',
 buggy='def valid_order(values,compare):\n    return all(compare(x,x)==0 for x in values)\n',
 gold='def valid_order(values,compare):\n    for x in values:\n        for y in values:\n            if (x==y and compare(x,y)!=0) or (x!=y and compare(x,y)==0) or compare(x,y)!=-compare(y,x): return False\n            for z in values:\n                if compare(x,y)<0 and compare(y,z)<0 and compare(x,z)>=0: return False\n    return True\n',
 mutant='def valid_order(values,compare):\n    return all((compare(x,y)==0)==(x==y) and compare(x,y)==-compare(y,x) for x in values for y in values)\n',
 tests='def ascending(x,y): return (x>y)-(x<y)\ndef descending(x,y): return (x<y)-(x>y)\ndef cyclic(x,y): return 0 if x==y else (-1 if (y-x)%3==1 else 1)\nfor values in [[],[9],[0,1,2],[4,-2,9]]:\n    saved=list(values)\n    assert solution.valid_order(values,ascending) is True\n    assert solution.valid_order(values,descending) is True\n    assert values==saved\nassert solution.valid_order([0,1,2],cyclic) is False\nassert solution.valid_order([0,1],lambda x,y:0) is False\nassert solution.valid_order([0,1],lambda x,y:0 if x==y else -1) is False\nassert solution.valid_order([0],lambda x,y:1) is False\n'),
 'mcp-json-pointer-path': dict(domain='mcp',cluster='local-schema-error-json-pointer-escaping',
 task='Repair pointer(parts). This local tool-schema error-path adapter receives a list of string object keys. Encode it as a JSON Pointer: empty list gives empty string; otherwise prefix each encoded key with slash. Within each key replace tilde by ~0 and slash by ~1, preserving all other characters, including empty keys and spaces. Preserve parts. This task does not implement or test an MCP server.',
 buggy='def pointer(parts):\n    return "/"+"/".join(parts)\n',
 gold='def pointer(parts):\n    return "".join("/"+p.replace("~","~0").replace("/","~1") for p in parts)\n',
 mutant='def pointer(parts):\n    return "".join("/"+p.replace("/","~1").replace("~","~0") for p in parts)\n',
 tests='cases=[([],""),([""],"/"),(["a","b"],"/a/b"),(["a/b","~"],"/a~1b/~0"),(["~1","/"," "],"/~01/~1/ "),(["", ""],"//")]\nfor parts,expected in cases:\n    saved=list(parts)\n    assert solution.pointer(parts)==expected\n    assert parts==saved\n')
}


def main():
    previous=json.loads((ROOT/'data/round235_development_manifest.json').read_text())
    assert not set(CASES)&{t['task'] for t in previous['tasks']}
    out=ROOT/'outputs/round237_scenario_validation.json'
    report=ROOT/'ROUND237_SCENARIO_EXPANSION_2026-11-09.md'
    assert not out.exists() and not report.exists()
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round237_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            path=folder/filename
            # Draft fixtures may be regenerated before the first successful validation.
            path.write_text(content)
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    payload=dict(authored_tasks=74,integrated_tasks=70,model_generations=0,independent_reviews=0,
        traces=traces,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        overlap_review=['Compare connectivity with dependency-cycle graph tasks.',
            'Revoked signers overlaps quorum, distinct approvals and veto: do not count independent yet.',
            'Comparator oracle must be compared with existing finite functional oracles.',
            'JSON Pointer escaping overlaps escaped-field and resource-template tasks.'])
    out.write_text(json.dumps(payload,indent=2)+'\n')
    lines=['# R237：四项新增公开开发契约','','实际通过12次评分器执行：4个参考修复通过，4个原始错误与4个定向变体均失败。模型推理0条。','',
        '|任务|验收机制|','|---|---|']
    for name,c in CASES.items(): lines.append('|'+name+'|'+c['cluster']+'|')
    lines+=['','作者任务累计74，当前统一清单仍70。新增任务未整合、未做模型运行、未独立审核；不能称74个独立语义场景。', '',
        '参考实现通过与定向变体失败只证明已执行测试有基本区分力，不证明评分器覆盖所有可能错误。所有公开测试属于开发探针。', '',
        '## 重叠审查项目','']+['- '+s for s in payload['overlap_review']]
    report.write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(authored_tasks=74,integrated_tasks=70,executions=12,gold_passed=4,negative_failed=8,model_generations=0)))


if __name__=='__main__':main()

