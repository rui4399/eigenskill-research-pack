"""Paired old/supplementary grading of frozen real model outputs."""
import hashlib
import json
from collections import defaultdict
from round171_real_projects import ROOT
from round179_project_repair import grade
from round248_requirement_coverage import CHECKS

def score(case,raw):
    try:
        result=grade(case,raw)
        return dict(success=result['exit_code']==0,execution=result,error=None)
    except (ValueError,SyntaxError) as e:
        return dict(success=False,execution=None,error=str(e))

def main():
    out=ROOT/'outputs/round249_historical_coverage.json'
    stream=ROOT/'outputs/round249_historical_coverage.jsonl'
    report=ROOT/'ROUND249_HISTORICAL_COVERAGE_2026-11-09.md'
    assert not any(p.exists() for p in (out,stream,report))
    files=sorted((ROOT/'outputs').glob('round191_*_control_behavior.jsonl'))
    assert len(files)==5
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    checks={name:(cases[name],probe) for name,cases,_,_,probe in CHECKS}
    rows=[]; groups=defaultdict(lambda:dict(records=0,old_pass=0,augmented_pass=0,pass_to_fail=0,execution_calls=0))
    with stream.open('x',encoding='utf-8') as f:
        for path in files:
            seen=set()
            for line_no,line in enumerate(path.read_text().splitlines(),1):
                row=json.loads(line)
                if row['task'] not in checks:continue
                key=(row['task'],row['condition']);assert key not in seen;seen.add(key)
                case,probe=checks[row['task']]
                assert case['tests'] in row['user'] and case['task'] in row['user']
                old=score(case,row['raw_output'])
                new=score(dict(case,tests=case['tests']+'\n'+probe),row['raw_output'])
                assert old['success']==row['success'],(path.name,key,'historical mismatch')
                assert not (new['success'] and not old['success'])
                result=dict(source=str(path.relative_to(ROOT)),line=line_no,model=row['model'],task=row['task'],condition=row['condition'],historical_success=row['success'],old=old,augmented=new,raw_output_sha256=hashlib.sha256(row['raw_output'].encode()).hexdigest())
                rows.append(result);f.write(json.dumps(result)+'\n');f.flush()
                g=groups[row['model']];g['records']+=1;g['old_pass']+=old['success'];g['augmented_pass']+=new['success'];g['pass_to_fail']+=old['success'] and not new['success'];g['execution_calls']+=sum(r['execution'] is not None for r in (old,new))
            assert len(seen)==30,(path.name,len(seen))
    assert len(rows)==150
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in hashes.items())
    payload=dict(records=150,grading_attempts=300,actual_execution_calls=sum(g['execution_calls'] for g in groups.values()),historical_reproduction_mismatches=0,model_generations=0,source_sha256=hashes,by_model=dict(groups),scope='3 existing authored tasks x 10 conditions x 5 models; supplementary diagnostic only')
    out.write_text(json.dumps(payload,indent=2)+'\n')
    lines=['# R249：真实历史输出的补充验收配对复查','',
        '对R191五模型冻结输出中的三道任务、十条件共150条记录，分别运行旧验收和R248补充验收，共300次评分尝试。格式/安全检查拒绝的输出没有进入执行；实际执行调用数见下表。未生成新模型输出。',
        '旧验收重现与历史success标签150/150一致。原始JSONL文件SHA不变，历史标签未修改。','',
        '|模型|记录数|旧验收通过|补充验收通过|通过转失败|实际执行调用|','|---|---:|---:|---:|---:|---:|']
    for model,g in groups.items():lines.append(f"|{model}|{g['records']}|{g['old_pass']}|{g['augmented_pass']}|{g['pass_to_fail']}|{g['execution_calls']}|")
    lines+=['','三个语义任务重复用于模型与条件比较，150条不是150个独立场景。检查范围仅限sort输入保留、scope成功证据保留、chunk输入保留，不证明其他契约完整。',
        '零次通过转失败也不能证明测试漏洞无关紧要：已有成功样本可能很少；本轮只能回答这些特定探针是否改变这些已保存输出的判定。',
        '补充探针是在历史结果可见之后开发的作者诊断，不是预注册最终测试。不得将本结果当成独立复现、Skill因果机制或完整Skill长度效应证据。',
        '逐条返回码、错误栈和输出摘要见 outputs/round249_historical_coverage.jsonl；汇总及冻结输入SHA见同名JSON。']
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(payload))

if __name__=='__main__':main()
