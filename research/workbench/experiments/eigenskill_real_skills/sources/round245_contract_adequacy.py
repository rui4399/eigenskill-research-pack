"""Read-only historical contract audit plus explicitly supplementary acceptance probes."""
import copy
import hashlib
import json
from round171_real_projects import ROOT, CASES
from round179_project_repair import grade

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    paths=[ROOT/f'data/round{r}_development_manifest.json' for r in (230,240)]
    rawpath=ROOT/'outputs/round240_Qwen3.5-0.8B_paired_protocol.jsonl'
    preserved={str(p.relative_to(ROOT)):digest(p) for p in paths+[rawpath]}
    audits=[]
    for path in paths:
        manifest=json.loads(path.read_text())
        for name,case in CASES.items():
            task=next(t for t in manifest['tasks'] if t['task']==name)
            requirement=case['task']
            for suffix in (' Edit solution.py, then run python -I tests.py.', ' Edit solution.py and run python -I tests.py.'):
                requirement=requirement.replace(suffix,'')
            text=task['presentation']
            assert requirement in text and case['buggy'] in text and case['tests'] in text
            assert hashlib.sha256(text.encode()).hexdigest()==task['presentation_sha256']
            audits.append(dict(manifest=path.name,task=name,requirement=requirement,
                requirement_preserved=True,buggy_source_preserved=True,public_assertions_preserved=True))
    rows=[json.loads(line) for line in rawpath.read_text().splitlines()]
    passed=[r for r in rows if r['success']]
    assert len(passed)==1 and passed[0]['task']=='tenant-cache'
    # Supplementary contract probes are NOT retroactively added to historical grading.
    probe=copy.deepcopy(CASES['tenant-cache'])
    probe['tests']='''cache = {}; calls = []
def fetch(tenant, resource):
    key = solution.cache_key(tenant, resource)
    if key not in cache:
        calls.append((tenant, resource))
        cache[key] = (tenant, resource)
    return cache[key]
assert fetch('alpha:beta', 'invoice') == ('alpha:beta', 'invoice')
assert fetch('alpha', 'beta:invoice') == ('alpha', 'beta:invoice')
assert fetch('alpha:beta', 'invoice') == ('alpha:beta', 'invoice')
assert len(calls) == 2
'''
    trials=[]
    for label,source,expected in [('reference_tuple',probe['gold'],True),
                                  ('known_collision',"def cache_key(tenant, resource):\n    return tenant + ':' + resource\n",False),
                                  ('historical_public_pass',passed[0]['raw_output'],False)]:
        result=grade(probe,source)
        success=result['exit_code']==0
        assert success==expected,(label,result)
        trials.append(dict(label=label,success=success,execution=result))
    assert all(digest(ROOT/p)==value for p,value in preserved.items())
    payload=dict(scope='author contract audit and supplementary domain probe; not independent review or new model inference',
        model_generations=0,historical_scores_changed=False,independent_review=False,
        preserved_sha256=preserved,contracts=audits,supplementary_trials=trials,
        domain_limitation='Colon-bearing tenant/resource strings were not specified or excluded explicitly. Probe reveals an uncovered domain; it does not retroactively change frozen acceptance scores.',
        other_unsettled_domains={'retry-budget':'zero/negative budgets and non-RuntimeError exceptions',
            'page-offset':'nonpositive page numbers/sizes and noninteger inputs',
            'money-rounding':'invalid/nonfinite strings, extreme precision and Decimal context limits'})
    out=ROOT/'outputs/round245_contract_adequacy.json'
    report=ROOT/'ROUND245_CONTRACT_ADEQUACY_2026-11-09.md'
    assert not out.exists() and not report.exists()
    out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report.write_text('''# R245：任务规格保留与验收覆盖审计

本轮实际完成八项规格保留核验和三次补充子进程验收；没有模型生成，没有修改历史提示、输出、评分或评分器。属于作者开发审计，未经独立审核。

## 规格核验

R230 与 R240 四道题均保留原始语义需求、缺陷源码及公开断言。一基分页、重试预算包含首次调用、返回首次成功并在耗尽时抛错、十进制 HALF_UP 及退款要求均明确存在。不能根据模型生成的简短注释认定输入缺少这些约束。

## 补充碰撞探针

缓存键若使用冒号拼接，则 (`alpha:beta`, `invoice`) 与 (`alpha`, `beta:invoice`) 会映射到相同键。新增探针要求两个请求隔离且重复请求仍复用缓存。

|实现|补充探针|
|---|---|
|原始参考 tuple 键|通过|
|已知冒号拼接负对照|失败|
|R240 Qwen 唯一公开验收通过输出|失败|

这些是三次真实冻结评分器子进程执行，不是三次模型推理。历史 Qwen current 0/40、boundary 1/40 保留；这里只证明其唯一通过输出未覆盖新增字符串域，不能说历史分数已被重新计算。原任务没有明确限制或排除含冒号字符串，因此需要为未来版本明确输入域，再扩展验收，不能事后追认全域正确。

## 仍未确定的输入域

- 重试：零或负预算、非 RuntimeError 异常。
- 分页：非正页码、非正页大小、非整数参数。
- 金额：非法或非有限字符串、极大精度及 Decimal 上下文限制。

上述范围尚未约定，不应擅自添加惩罚性测试，也不应宣称参考实现覆盖这些范围。

## 研究含义与后续

这四题同时存在提交失败与算法/API失败。继续调整边界标记不足以建立 Skill 有效性。下一批应先冻结显式输入域和需求—断言对应表，保留参考通过及缺陷/变异失败检查，并实施真实独立审核；公开开发题的接口调整不能包装成独立复现。

本轮没有恢复 R63/R64 完整 Skill 对短规则比较，也不能恢复长 Skill 损害能力的已撤回解释。78 道作者开发题仍不等于 78 个已认证独立场景；校准与最终测试不应提前用于选择接口。

完整执行结果与历史文件校验哈希：outputs/round245_contract_adequacy.json。
''',encoding='utf-8')
    print(json.dumps(dict(contract_checks=len(audits),supplementary_executions=len(trials),
        supplementary_success=[t['success'] for t in trials],model_generations=0,historical_files_unchanged=True)))

if __name__=='__main__':main()
