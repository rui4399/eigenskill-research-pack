"""Supplementary contract coverage probes. Frozen scores remain unchanged."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round179_project_repair import grade

CHECKS = [
    ('property-sort-oracle', C173, 'invalid_result_input_preservation',
     'from collections import Counter\ndef valid_sort(original,result):\n    ok=result==sorted(result) and Counter(original)==Counter(result)\n    if not ok: original.sort()\n    return ok\n',
     "a=[3,1,1]; b=[1,3]; assert solution.valid_sort(a,b) is False\nassert a==[3,1,1] and b==[1,3]\n"),
    ('verify-scope-binding', C181, 'failure_does_not_erase_success',
     'def covered(environment,required,evidence):\n    latest={r["check"]:r["passed"] for r in evidence if r["environment"]==environment}\n    return all(latest.get(c) is True for c in set(required))\n',
     "e=[{'environment':'prod','check':'unit','passed':True},{'environment':'prod','check':'unit','passed':False}]\nassert solution.covered('prod',['unit'],e) is True\nassert solution.covered('prod',['unit'],list(reversed(e))) is True\n"),
    ('property-chunk-reassembly', C181, 'input_preservation',
     'def valid_chunks(original,chunks,size):\n    ok=chunks==[original[i:i+size] for i in range(0,len(original),size)]\n    original.reverse()\n    return ok\n',
     'a=[1,2,3]; b=[[1,2],[3]]\nassert solution.valid_chunks(a,b,2) is True\nassert a==[1,2,3] and b==[[1,2],[3]]\n'),
]

def main():
    out=ROOT/'outputs/round248_requirement_coverage.json'
    report=ROOT/'ROUND248_REQUIREMENT_COVERAGE_2026-11-09.md'
    assert not out.exists() and not report.exists()
    files=[ROOT/'data/round243_development_manifest.json', Path(__file__).with_name('round173_cross_domain_projects.py'), Path(__file__).with_name('round181_scenario_expansion.py')]
    for folder in ('round173_cross_domain_projects','round181_development_projects'):
        files.extend(p for p in (ROOT/'data'/folder).rglob('*') if p.is_file())
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    rows=[]
    for name,cases,requirement,mutant,probe in CHECKS:
        case=cases[name]
        trials=[]
        for protocol,tests in [('frozen',case['tests']),('supplementary',case['tests']+'\n'+probe)]:
            for variant,source in [('gold',case['gold']),('extra_mutant',mutant)]:
                result=grade(dict(case,tests=tests),source)
                expected=protocol=='frozen' or variant=='gold'
                assert (result['exit_code']==0)==expected,(name,protocol,variant,result)
                trials.append(dict(protocol=protocol,variant=variant,source=source,expected_success=expected,result=result))
        rows.append(dict(task=name,requirement=requirement,task_text=case['task'],supplementary_probe=probe,trials=trials))
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items())
    out.write_text(json.dumps(dict(model_generations=0,independent_review=False,historical_rescoring=False,unchanged_sha256=before,tasks=rows),indent=2)+'\n',encoding='utf-8')
    report.write_text('\n'.join([
        '# R248：显式需求的验收漏检检查','',
        '执行12次评分器调用：三个参考实现在旧测试和补充测试中均通过；三个额外错误实现均通过旧测试、被补充测试拒绝。没有模型推理，没有修改历史任务或历史分数。','',
        '|任务|原文已明确的要求|旧测试对额外错误实现|补充探针|',
        '|---|---|---|---|',
        '|property-sort-oracle|输入不得修改，包括判为无效的情况|通过|检测到无效分支排序输入|',
        '|verify-scope-binding|失败证据不得抹去已有成功证据|通过|检测到错误采用最后记录语义|',
        '|property-chunk-reassembly|不得修改输入|通过|检测到反转原输入|','',
        '这些是已明确契约的覆盖漏洞，不是新增输入语义。R247中78个参考实现通过、156个原有负例被拒绝，只能证明那些有限检查通过，不能证明验收完整。','',
        '这里的额外错误实现是作者编写的敏感性探针，不是模型输出。不能从三个反例推算模型真实错误率、漏检率或Skills收益。尚未对历史模型输出运行这些补充探针；历史public-pass标签维持原义。','',
        '建议后续为开发协议建立新的版本与逐项需求映射，并分别报告旧公共测试通过和增强验收通过。冻结校准/最终集之前仍需要真实独立的适用性与场景族审核。当前78题不因此成为78个已认证独立场景。','',
        '逐次源码、返回码、错误栈及输入文件SHA见 outputs/round248_requirement_coverage.json。'
    ])+'\n',encoding='utf-8')
    print(json.dumps(dict(executions=12,gold_passes=6,extra_mutants_old_pass=3,extra_mutants_supplementary_rejected=3,historical_files_unchanged=True,model_generations=0)))

if __name__=='__main__':main()
