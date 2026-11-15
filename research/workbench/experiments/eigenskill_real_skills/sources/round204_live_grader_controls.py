"""Positive/negative controls for every R191 task; no run artifacts modified."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round186_scenario_expansion import CASES as C186
from round179_project_repair import grade

def main():
    manifest_path=ROOT/'data/round188_control_manifest_v2.json'
    manifest=json.loads(manifest_path.read_text())
    cases={**C171,**C173,**C181,**C186}
    assert set(cases)=={t['task'] for t in manifest['tasks']}
    source_dir=Path(__file__).parent
    names=['round179_project_repair.py','round172_isolated_python.py','round171_real_projects.py',
           'round173_cross_domain_projects.py','round181_scenario_expansion.py','round186_scenario_expansion.py']
    hashes={name:hashlib.sha256((source_dir/name).read_bytes()).hexdigest() for name in names}
    traces=[]
    for task,case in cases.items():
        for variant in ('gold','buggy','mutant'):
            result=grade(case,case[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(task,variant,result)
            traces.append(dict(task=task,variant=variant,result=result))
    assert hashes=={name:hashlib.sha256((source_dir/name).read_bytes()).hexdigest() for name in names}
    result=dict(passed=True,tasks=len(cases),executions=len(traces),gold_pass=22,
        buggy_rejected=22,mutant_rejected=22,source_hashes=hashes,
        manifest_sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),traces=traces,
        scope='Authored fixture controls only; no model regrading or score changes; does not prove exhaustive grader correctness.')
    (ROOT/'outputs/round204_grader_controls.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'ROUND204_GRADER_CONTROLS_2026-11-09.md').write_text(
        '# R204：R191全部22场景的评分正负对照\n\n实际完成66次隔离执行：22个参考解全部通过，22个原缺陷与22个针对性mutant全部失败。当前冻结评分器能够接受这些任务的正确实现，并拒绝已知错误实现；因此不能将模型成功率地板直接归因为评分器一律判错。\n\n这不证明评分器穷尽所有正确实现，也不排除输出契约、任务难度和小模型能力限制。未修改R191的输入、答案、评分器或运行状态；不产生新的模型行为记录。完整逐项执行证据和源码哈希保存在JSON中。\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['passed','tasks','executions','gold_pass','buggy_rejected','mutant_rejected']}))

if __name__=='__main__':
    main()
