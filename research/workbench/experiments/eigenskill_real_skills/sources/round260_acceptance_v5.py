"""Integrate four public candidates in a future manifest, preserving live R251."""
import copy
import hashlib
import importlib
import json
from round171_real_projects import ROOT
from round179_project_repair import grade
from round196_expanded_preflight import main as preflight
from round259_development_candidates import CASES

def sha(b):
    return hashlib.sha256(b.encode() if isinstance(b,str) else b).hexdigest()

def main():
    parent=ROOT/'data/round257_development_acceptance_v4.json'
    target=ROOT/'data/round260_development_acceptance_v5.json'
    evidence=ROOT/'outputs/round260_acceptance_regression.json'
    stream=ROOT/'outputs/round260_acceptance_executions.jsonl'
    assert not any(p.exists() for p in (target,evidence,stream))
    frozen=parent.read_bytes(); manifest=json.loads(frozen)
    old=copy.deepcopy(manifest['tasks']); refs=copy.deepcopy(manifest['references'])
    contracts={c['task']:c for c in manifest['supplementary_contracts']}
    skills=dict(debugging='systematic-debugging',verification='verification-before-completion',property='property-based-testing',mcp='mcp-builder')
    for name,c in CASES.items():
        presentation=('Repair solution.py. Return the complete solution.py source, raw or in one Python fenced block, without explanation. Preserve signatures. The public assertions use a separately loaded solution module; do not copy their loader or tests into solution.py. No files, processes, or network access.\n\nTask:\n'+c['task']+'\n\nsolution.py:\n'+c['buggy']+'\nPublic assertions (not solution.py):\n'+c['tests'])
        manifest['tasks'].append(dict(task=name,source_round=259,domain=c['domain'],cluster=c['cluster'],split='development',independent_review=False,proposed_skill=skills[c['domain']],relation_review='pending',presentation=presentation,presentation_sha256=sha(presentation),task_sha256=sha(c['task']),tests_sha256=sha(c['tests']),buggy_sha256=sha(c['buggy']),acceptance_version='development-v5-r260'))
        contracts[name]=dict(task=name,task_requirement=c['task'],tests=c['tests'],coverage_status='finite_author_tests_not_complete')
    trials=[]
    with stream.open('x',encoding='utf-8') as out:
        for t in manifest['tasks']:
            n=t['source_round']; mod={171:'round171_real_projects',173:'round173_cross_domain_projects',253:'round253_development_candidates',256:'round256_development_candidates',259:'round259_development_candidates'}.get(n,f'round{n}_scenario_expansion')
            c=copy.deepcopy(importlib.import_module(mod).CASES[t['task']])
            c['tests']=contracts[t['task']]['tests']
            assert c['buggy'] in t['presentation']
            assert all(line in t['presentation'] for line in c['tests'].splitlines() if line.strip())
            for variant in ('gold','buggy','mutant'):
                result=grade(c,c[variant]); actual=result['exit_code']==0
                row=dict(task=t['task'],variant=variant,expected_success=variant=='gold',actual_success=actual,result=result)
                out.write(json.dumps(row)+'\n');out.flush();trials.append(row)
                assert actual==(variant=='gold'),row
    assert len(trials)==270 and len(manifest['tasks'])==len(contracts)==90
    assert manifest['tasks'][:86]==old and manifest['references']==refs and parent.read_bytes()==frozen
    manifest.update(acceptance_version='development-v5-r260',parent_manifest_sha256=sha(frozen),supplementary_contracts=list(contracts.values()),scope='90 authored public development tasks; independence and applicability unreviewed; future version, not live R251')
    manifest['implemented'] = dict(development=90, calibration=0, final=0)
    manifest['count_semantics'] = 'Authored development tasks, not independently reviewed scenes; live R251 remains 78 tasks.'
    target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    evidence.write_text(json.dumps(dict(tasks=90,executions=270,reference_passes=90,negative_rejections=180,model_generations=0,parent_sha256=sha(frozen),manifest_sha256=sha(target.read_bytes()),old_86_task_records_unchanged=True,independent_review=False),indent=2)+'\n')
    preflight(target,ROOT/'outputs/round260_complete_input_preflight.json',ROOT/'ROUND260_COMPLETE_INPUT_PREFLIGHT_2026-11-09.md',expected_tasks=90,round_number=260)
    report=ROOT/'ROUND260_COMPLETE_INPUT_PREFLIGHT_2026-11-09.md'
    report.write_text(report.read_text().replace('场景','作者开发任务').replace('R191继续使用原22作者开发任务冻结输入，本轮不修改运行中批次。','R251继续使用原R250的78题冻结输入，本清单不替换运行中批次。'),encoding='utf-8')
    assert parent.read_bytes()==frozen
    print(json.dumps(dict(tasks=90,executions=270,tokenizer_checks=4500,model_generations=0)),flush=True)

if __name__=='__main__':main()

