"""Correct inherited counters and independently read back R260 evidence.

Only metadata changes: tokenized task presentations and references stay identical.
"""
import hashlib
import json
from round171_real_projects import ROOT

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    path=ROOT/'data/round260_development_acceptance_v5.json'
    parent=ROOT/'data/round257_development_acceptance_v4.json'
    m=json.loads(path.read_bytes()); old=json.loads(parent.read_bytes())
    before=digest(path)
    assert m['tasks'][:86]==old['tasks'] and m['references']==old['references']
    m['implemented']=dict(development=90,calibration=0,final=0)
    m['count_semantics']='Authored development tasks, not independently reviewed scenes; live R251 remains 78 tasks.'
    path.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    after=digest(path)
    regression=ROOT/'outputs/round260_acceptance_regression.json'
    r=json.loads(regression.read_bytes())
    assert r['manifest_sha256']==before and r['parent_sha256']==digest(parent)
    r.update(manifest_sha256=after,pre_metadata_correction_sha256=before,
             metadata_correction='Inherited implemented.development 78 corrected to authored task count 90; task and reference bytes unchanged.')
    regression.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    pp=ROOT/'outputs/round260_complete_input_preflight.json'
    p=json.loads(pp.read_bytes()); assert p['manifest_sha256']==before
    p.update(manifest_sha256=after,pre_metadata_correction_sha256=before,
             metadata_only_correction=True)
    assert p['records']==len(p['rows'])==4500
    assert all(row['complete_input'] and row['prompt_tokens']+row['max_new_tokens']<=row['context_budget'] for row in p['rows'])
    pp.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    rows=[json.loads(line) for line in (ROOT/'outputs/round260_acceptance_executions.jsonl').read_text().splitlines()]
    assert len(rows)==270 and len({(r['task'],r['variant']) for r in rows})==270
    assert all(r['actual_success']==r['expected_success'] for r in rows)
    assert sum(r['actual_success'] for r in rows)==90
    result=dict(tasks=90,executions=270,reference_passes=90,negative_rejections=180,
                tokenizer_checks=4500,manifest_sha256=after,parent_sha256=digest(parent),
                metadata_before_sha256=before,task_and_reference_records_unchanged=True,
                independent_review=False,model_generations=0,summary=p['summary'])
    (ROOT/'outputs/round260_final_readback.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
