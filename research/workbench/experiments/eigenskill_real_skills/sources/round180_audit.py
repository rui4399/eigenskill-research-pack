import hashlib,json
from pathlib import Path
from transformers import AutoTokenizer
from round180_project_repair import ROOT,CASES,PROTOCOL,grade,test_source

def main():
    out=ROOT/'outputs/round180_smol_project_repair.jsonl'
    rows=[json.loads(x) for x in out.read_text().splitlines()]
    manifest=json.loads(out.with_suffix('.manifest.json').read_text())
    previous=json.loads((ROOT/'outputs/round179_qwen25_project_repair.manifest.json').read_text())
    for key in ('protocol','cases','references'):
        assert manifest[key]==previous[key]
    assert len(rows)==12
    assert {(r['task'],r['condition']) for r in rows}=={(t,c) for t in CASES for c in ('none','domain_skill')}
    assert manifest['cases']==CASES and manifest['protocol']==PROTOCOL
    assert hashlib.sha256((ROOT/'sources/round180_project_repair.py').read_bytes()).hexdigest()==manifest['runner_sha256']
    for domain,skill in [('verification','verification-before-completion'),('property','property-based-testing'),('mcp','mcp-builder')]:
        assert manifest['references'][domain]==(ROOT/'data/cross_family_skill_snapshots'/skill/'SKILL.md').read_text()
    tok=AutoTokenizer.from_pretrained(manifest['model'],local_files_only=True)
    assert hashlib.sha256(tok.chat_template.encode()).hexdigest()==manifest['template_sha256']
    records=[]
    for r in rows:
        case=CASES[r['task']]
        ref='' if r['condition']=='none' else manifest['references'][case['domain']]
        user=PROTOCOL+'\nReference:\n'+ref+'\nTask:\n'+case['task']+'\nsolution.py:\n'+case['buggy']+'\nPublic regression tests:\n'+test_source(case)
        assert user==r['user']
        assert tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)==r['prompt']
        assert len(tok(r['prompt'],add_special_tokens=False).input_ids)==r['prompt_tokens']
        assert r['prompt_tokens']+r['max_new_tokens']<=r['context_budget']
        assert tok.decode(r['output_ids'],skip_special_tokens=True)==r['raw_output']
        result=None;error=None
        try:result=grade(case,r['raw_output'])
        except (ValueError,SyntaxError) as e:error=str(e)
        assert result==r['execution'] and error==r['error']
        assert r['success']==bool(result and result['exit_code']==0)
        assert r['budget_reached']==(len(r['output_ids'])>=r['max_new_tokens'])
        assert r['dtype']=='bfloat16' and r['quantized'] is False
        records.append(dict(task=r['task'],condition=r['condition'],success=r['success'],error=error,execution=result))
    validation=[]
    for name,case in CASES.items():
        for variant in ('buggy','gold','mutant','fenced_gold'):
            raw='```python\n'+case['gold']+'\n```' if variant=='fenced_gold' else case[variant]
            result=grade(case,raw)
            assert (result['exit_code']==0)==(variant in ('gold','fenced_gold'))
            validation.append(dict(task=name,variant=variant,result=result))
    summary=dict(audit_passed=True,generations=12,semantic_scenes=6,independently_reviewed=0,
        prompt_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)],
        context_budgets=sorted({r['context_budget'] for r in rows}),max_new_tokens=768,
        budget_exhaustions=sum(r['budget_reached'] for r in rows),
        conditions={c:dict(total=6,success=sum(r['success'] for r in rows if r['condition']==c),parse_errors=sum(r['error'] is not None for r in rows if r['condition']==c)) for c in ('none','domain_skill')},records=records,validation=validation)
    (ROOT/'outputs/round180_audit.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('records','validation')}))

if __name__=='__main__':main()
