"""Versioned supplementary development acceptance; preserve frozen history."""
import copy
import hashlib
import importlib
import json
from round171_real_projects import ROOT
from round179_project_repair import grade
from round248_requirement_coverage import CHECKS
from round196_expanded_preflight import main as preflight

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    oldpath=ROOT/'data/round243_development_manifest.json'
    target=ROOT/'data/round250_development_acceptance_v2.json'
    evidence=ROOT/'outputs/round250_acceptance_regression.json'
    stream=ROOT/'outputs/round250_acceptance_executions.jsonl'
    report=ROOT/'ROUND250_ACCEPTANCE_V2_2026-11-09.md'
    assert not any(p.exists() for p in (target,evidence,stream,report))
    before=digest(oldpath);manifest=json.loads(oldpath.read_text());old=copy.deepcopy(manifest)
    additions={n:(probe,mutant,requirement) for n,_,requirement,mutant,probe in CHECKS}
    contracts=[];trials=[];source_hashes={}
    with stream.open('x',encoding='utf-8') as f:
        for task in manifest['tasks']:
            n=task['source_round'];mod={171:'round171_real_projects',173:'round173_cross_domain_projects'}.get(n,f'round{n}_scenario_expansion')
            c=copy.deepcopy(importlib.import_module(mod).CASES[task['task']])
            source_hashes[f'sources/{mod}.py']=digest(ROOT/'sources'/f'{mod}.py')
            name=task['task'];probe=additions.get(name,('',None,None))[0]
            assert c['tests'] in task['presentation']
            if probe:
                task['presentation']+='\nSupplementary public assertions (acceptance-v2):\n'+probe
                c['tests']+='\n'+probe
            task['presentation_sha256']=hashlib.sha256(task['presentation'].encode()).hexdigest()
            task['acceptance_version']='development-v2-r250'
            contracts.append(dict(task=name,task_requirement=c['task'],tests=c['tests'],supplementary_probe=probe,requirement_target=additions.get(name,(None,None,None))[2],
                coverage_status='targeted_supplement_added_not_complete' if probe else 'original_finite_tests_semantic_coverage_pending'))
            variants=[(k,c[k],k=='gold') for k in ('gold','buggy','mutant')]
            if probe:variants.append(('r248_extra_mutant',additions[name][1],False))
            for variant,source,expected in variants:
                result=grade(c,source)
                row=dict(task=name,variant=variant,source=source,expected_success=expected,actual_success=result['exit_code']==0,result=result)
                trials.append(row);f.write(json.dumps(row)+'\n');f.flush()
                assert row['actual_success']==expected,(name,variant,result)
    assert len(contracts)==78 and len(trials)==237
    assert digest(oldpath)==before and all(digest(ROOT/p)==h for p,h in source_hashes.items())
    assert manifest['references']==old['references']
    assert sum(t['presentation']!=o['presentation'] for t,o in zip(manifest['tasks'],old['tasks']))==3
    manifest.update(acceptance_version='development-v2-r250',parent_manifest_sha256=before,
        supplementary_contracts=contracts,scope='78 authored public development tasks; 3 targeted test supplements; independence and applicability unreviewed')
    target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    evidence.write_text(json.dumps(dict(tasks=78,executions=237,gold_passed=78,negatives_rejected=159,model_generations=0,parent_sha256=before,manifest_sha256=digest(target),source_sha256=source_hashes,independent_review=False),indent=2)+'\n')
    preflight(target,ROOT/'outputs/round250_complete_input_preflight.json',ROOT/'ROUND250_COMPLETE_INPUT_PREFLIGHT_2026-11-09.md',expected_tasks=78,round_number=250)
    gate=json.loads((ROOT/'outputs/round250_complete_input_preflight.json').read_text())
    assert gate['records']==3900 and gate['manifest_sha256']==digest(target)
    gate_report=ROOT/'ROUND250_COMPLETE_INPUT_PREFLIGHT_2026-11-09.md'
    text=gate_report.read_text().replace('场景','作者开发任务').replace('R191继续使用原22作者开发任务冻结输入，本轮不修改运行中批次。','R191历史输出保持冻结；本轮没有启动模型推理。')
    gate_report.write_text(text,encoding='utf-8')
    report.write_text('''# R250：版本化增强开发验收与完整输入预检

新建 development-v2-r250 清单，保留全部78道作者开发任务及十条件参考文本，仅向三道任务追加R248已验证的公开断言。旧R243清单及所有任务源模块SHA保持不变。未覆盖的75题明确标注语义覆盖待审，三题也不宣称覆盖完整。

实际执行237次隔离验收：78个参考实现通过，156个原始缺陷/变异及3个额外变异被拒绝。对新清单实际执行五模型本地分词器/配置预检3900组，完整提示加768输出预算逐条不超过上下文上限。没有加载模型权重或生成回答。

新清单保存每题完整需求与验收代码、追加探针和覆盖状态；presentation中同时包含新增公开断言。未来生成必须用此版本输入并绑定其SHA，不能把旧提示生成的记录标成v2新实验。旧输出上的补充检查只算事后诊断。

没有新增独立语义场景，没有完成独立适用性审核。开发78/96、校准0/64、最终0/256；四Skills的312组独立关系审核仍待完成。此版本不是已经认证的Benchmark v1，也不建立H1/H2效应。

tenant-cache的冒号字符串域尚未在旧契约明确，本轮没有偷偷增加该惩罚项。其他未约定输入域保持待审。后续应先明确未来版本输入域、补齐场景与独立审核，再开展绑定冻结协议的新模型批次。

文件：data/round250_development_acceptance_v2.json；outputs/round250_acceptance_regression.json；outputs/round250_acceptance_executions.jsonl；outputs/round250_complete_input_preflight.json。
''',encoding='utf-8')
    print(json.dumps(dict(tasks=78,executions=237,tokenizer_checks=3900,changed_presentations=3,model_generations=0)))

if __name__=='__main__':main()
