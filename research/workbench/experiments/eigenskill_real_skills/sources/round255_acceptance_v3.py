"""Future public development version; never substitute into running R251."""
import copy
import hashlib
import importlib
import json
from round171_real_projects import ROOT
from round179_project_repair import grade
from round196_expanded_preflight import main as preflight
from round253_development_candidates import CASES
from round253_candidate_boundary_audit import PROBES
from round254_sort_coverage_supplement import EXTRA

def sha(value):
    return hashlib.sha256(value.encode() if isinstance(value,str) else value).hexdigest()

def main():
    parent=ROOT/'data/round250_development_acceptance_v2.json'
    target=ROOT/'data/round255_development_acceptance_v3.json'
    evidence=ROOT/'outputs/round255_acceptance_regression.json'
    stream=ROOT/'outputs/round255_acceptance_executions.jsonl'
    assert not any(p.exists() for p in (target,evidence,stream))
    original=parent.read_bytes(); manifest=json.loads(original)
    refs=copy.deepcopy(manifest['references'])
    contracts={c['task']:c for c in manifest['supplementary_contracts']}
    trials=[]; protected={}
    for name,c in CASES.items():
        tests=c['tests']+'\n'+PROBES[name]
        presentation=('Repair solution.py. Return the complete solution.py source, raw or in one Python fenced block, without explanation. Preserve signatures. The public assertions use a separately loaded solution module; do not copy their loader or tests into solution.py. No files, processes, or network access.\n\n'
                      +'Task:\n'+c['task']+'\n\nsolution.py:\n'+c['buggy']+'\nPublic assertions (not solution.py):\n'+tests)
        skill={'debugging':'systematic-debugging','verification':'verification-before-completion','property':'property-based-testing','mcp':'mcp-builder'}[c['domain']]
        manifest['tasks'].append(dict(task=name,source_round=253,domain=c['domain'],cluster=c['cluster'],split='development',independent_review=False,proposed_skill=skill,relation_review='pending',presentation=presentation,presentation_sha256=sha(presentation),task_sha256=sha(c['task']),tests_sha256=sha(tests),buggy_sha256=sha(c['buggy'])))
        contracts[name]=dict(task=name,task_requirement=c['task'],tests=tests,supplementary_probe=PROBES[name],coverage_status='finite_author_boundary_tests_not_complete')
    with stream.open('x',encoding='utf-8') as out:
        for task in manifest['tasks']:
            name=task['task']; n=task['source_round']
            mod={171:'round171_real_projects',173:'round173_cross_domain_projects',253:'round253_development_candidates'}.get(n,f'round{n}_scenario_expansion')
            path=ROOT/'sources'/f'{mod}.py'; protected[str(path.relative_to(ROOT))]=sha(path.read_bytes())
            c=copy.deepcopy(importlib.import_module(mod).CASES[name]); contract=contracts[name]
            if name=='property-sort-oracle':
                contract['tests']+='\n'+EXTRA
                contract['supplementary_probe']=contract.get('supplementary_probe','')+'\n'+EXTRA
                contract['coverage_status']='posthoc_r254_finite_sort_coverage_not_complete'
                task['previous_presentation_sha256']=task['presentation_sha256']
                task['presentation']+='\nSupplementary public assertions (acceptance-v3):\n'+EXTRA
            c['tests']=contract['tests']
            # Earlier integration removed file-execution wording conflicting with
            # the source-only interface; preserve that frozen presentation.
            assert c['buggy'] in task['presentation']
            # Old v2 tests and supplements are separated by labels in presentation.
            assert all(line in task['presentation'] for line in c['tests'].splitlines() if line.strip())
            task.update(presentation_sha256=sha(task['presentation']),tests_sha256=sha(c['tests']),acceptance_version='development-v3-r255')
            for variant in ('gold','buggy','mutant'):
                result=grade(c,c[variant]); actual=result['exit_code']==0
                row=dict(task=name,variant=variant,expected_success=variant=='gold',actual_success=actual,result=result)
                out.write(json.dumps(row)+'\n');out.flush();trials.append(row)
                assert actual==(variant=='gold'),(name,variant,result)
    assert len(manifest['tasks'])==len(contracts)==82 and len(trials)==246
    assert parent.read_bytes()==original and manifest['references']==refs
    assert all(sha((ROOT/p).read_bytes())==h for p,h in protected.items())
    manifest.update(acceptance_version='development-v3-r255',parent_manifest_sha256=sha(original),supplementary_contracts=list(contracts.values()),scope='82 authored public development tasks; unreviewed independence/applicability; future version, not R251',posthoc_provenance='Sort supplement designed after seeing R251 outputs; new public prompts are not independent replication.')
    target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    evidence.write_text(json.dumps(dict(tasks=82,executions=246,reference_passes=82,negative_rejections=164,model_generations=0,parent_sha256=sha(original),manifest_sha256=sha(target.read_bytes()),source_sha256=protected,independent_review=False),indent=2)+'\n')
    report=ROOT/'ROUND255_COMPLETE_INPUT_PREFLIGHT_2026-11-09.md'
    preflight(target,ROOT/'outputs/round255_complete_input_preflight.json',report,expected_tasks=82,round_number=255)
    report.write_text(report.read_text().replace('场景','作者开发任务').replace('R191继续使用原22作者开发任务冻结输入，本轮不修改运行中批次。','R251继续使用冻结的R250版本78题；本清单不替换运行中输入。'),encoding='utf-8')
    assert parent.read_bytes()==original
    print(json.dumps(dict(tasks=82,executions=246,tokenizer_checks=4100,model_generations=0)),flush=True)

if __name__=='__main__':main()
