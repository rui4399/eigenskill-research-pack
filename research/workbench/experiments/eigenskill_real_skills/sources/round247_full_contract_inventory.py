"""Execute all integrated development reference/negative contracts and expose review gaps."""
import ast
import hashlib
import importlib
import json
from round171_real_projects import ROOT
from round179_project_repair import grade

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    manifest_path=ROOT/'data/round243_development_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    assert len(manifest['tasks'])==78
    out=ROOT/'outputs/round247_full_contract_inventory.json'
    stream_path=ROOT/'outputs/round247_contract_executions.jsonl'
    report=ROOT/'ROUND247_FULL_CONTRACT_INVENTORY_2026-11-09.md'
    assert not any(p.exists() for p in (out,stream_path,report)), 'Never overwrite an existing audit'
    modules={171:'round171_real_projects',173:'round173_cross_domain_projects'}
    rows=[];traces=[];sources={};before=sha(manifest_path)
    with stream_path.open('x') as stream:
        for task in manifest['tasks']:
            number=task['source_round']
            module=modules.get(number,f'round{number}_scenario_expansion')
            cases=importlib.import_module(module).CASES
            case=cases[task['task']]
            source_path=ROOT/'sources'/f'{module}.py'
            sources[str(source_path.relative_to(ROOT))]=sha(source_path)
            text=task['presentation']
            assert hashlib.sha256(text.encode()).hexdigest()==task['presentation_sha256']
            requirement=case['task']
            for suffix in (' Edit solution.py, then run python -I tests.py.', ' Edit solution.py and run python -I tests.py.'):
                requirement=requirement.replace(suffix,'')
            assert requirement in text,(task['task'],'requirement mismatch')
            assert case['buggy'] in text and case['tests'] in text,(task['task'],'fixture mismatch')
            syntax=ast.parse(case['tests'])
            row=dict(task=task['task'],source_round=number,requirement=requirement,
                public_tests=case['tests'],assertion_syntax_nodes=sum(isinstance(n,ast.Assert) for n in ast.walk(syntax)),
                requirement_source_preserved=True,input_domain_review='pending',
                requirement_to_assertion_semantic_review='pending',independent_applicability_review='pending',trials=[])
            for variant in ('gold','buggy','mutant'):
                result=grade(case,case[variant])
                trial=dict(task=task['task'],variant=variant,expected_success=variant=='gold',
                    actual_success=result['exit_code']==0,result=result)
                trial['matches_expected']=trial['actual_success']==trial['expected_success']
                stream.write(json.dumps(trial)+'\n');stream.flush()
                traces.append(trial);row['trials'].append(trial)
            rows.append(row)
            print(json.dumps(dict(task=task['task'],completed=len(rows),matches_expected=all(t['matches_expected'] for t in row['trials']))),flush=True)
    assert sha(manifest_path)==before
    assert all(sha(ROOT/p)==value for p,value in sources.items())
    failures=[dict(task=t['task'],variant=t['variant']) for t in traces if not t['matches_expected']]
    payload=dict(scope='all 78 authored public development contracts; execution regression and pending semantic review inventory',
        manifest_sha256=before,source_sha256=sources,model_generations=0,independent_reviews=0,
        tasks=len(rows),executions=len(traces),expectation_mismatches=failures,rows=rows,
        limitations=['Assertion AST counts are syntax counts, not test cases or coverage metrics.',
          'Passing the chosen gold and rejecting two chosen negatives does not establish oracle completeness.',
          'Requirement preservation does not establish that all input domains are explicit.',
          'No independent applicability/family reviews were performed.'])
    out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lines=['# R247：78道开发任务全量契约执行与待审清单','',
        f'实际执行{len(traces)}次冻结评分器：每题参考、原缺陷、定向变异各一次。预期不一致项：{len(failures)}。',
        '没有模型生成，不改变历史提示、模型输出、评分器或分数。原始需求、缺陷源码及公开断言均核对在集成提示中保留。',
        '完整清单逐题保留需求全文、公开断言、断言语法节点数、三次执行结果及错误栈。断言节点数不是运行用例数，也不是覆盖率。','',
        '|任务|参考通过|缺陷被拒绝|变异被拒绝|','|---|---|---|---|']
    for row in rows:
        a,b,c=row['trials']
        lines.append('|'+row['task']+'|'+str(a['actual_success'])+'|'+str(not b['actual_success'])+'|'+str(not c['actual_success'])+'|')
    lines += ['', '## 未完成的审核', '',
        '78题的输入域审核和需求—断言语义映射均明确标为pending；没有将机械字符串核验冒充语义审核。312组Skill适用性及场景族独立审核仍待完成。',
        '参考通过与两类负对照失败只能证明当前检查检出了这些已知错误，不能排除R245所揭示的漏检。',
        '当前任务仍是作者公开开发题，不是78个已认证独立场景；校准与最终测试未动。本轮不能支持H1/H2效应，更不能恢复完整Skill损害能力的旧结论。',
        '', '## 复核资料', '',
        '- outputs/round247_full_contract_inventory.json：逐题需求、验收与待审字段。',
        '- outputs/round247_contract_executions.jsonl：逐次实际执行记录。',
        '- sources/round247_full_contract_inventory.py：可复现入口（拒绝覆盖已有审计）。']
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(tasks=len(rows),executions=len(traces),expectation_mismatches=failures,model_generations=0)))
    assert not failures,'Acceptance regression found; inspect recorded evidence'

if __name__=='__main__':main()
