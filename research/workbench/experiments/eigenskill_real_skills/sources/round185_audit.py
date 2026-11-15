"""Reconstruct tokenization and replay isolated grading for all 90 records."""
import json,hashlib
from collections import Counter
from transformers import AutoTokenizer
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round179_project_repair import grade
from round183_input_preflight import sha

def main():
    rows=[json.loads(s) for s in (ROOT/'outputs/round185_qwen25_development_matrix.jsonl').read_text().splitlines()]
    assert len(rows)==len({(r['task'],r['condition']) for r in rows})==90
    pre=json.loads((ROOT/'outputs/round183_input_preflight.json').read_text())
    expected={(r['task'],r['condition']):r for r in pre['rows'] if r['model']=='OLMo-2-0425-1B-Instruct'}
    tok=AutoTokenizer.from_pretrained('/home/rui/models/OLMo-2-0425-1B-Instruct',local_files_only=True)
    cases={**C171,**C173,**C181}
    for row in rows:
        e=expected[(row['task'],row['condition'])]
        assert sha(row['prompt'])==e['prompt_sha256'] and sha(row['user'])==e['user_sha256']
        assert tok.apply_chat_template([dict(role='user',content=row['user'])],**e['template_kwargs'])==row['prompt']
        assert len(tok(row['prompt'],add_special_tokens=False).input_ids)==row['prompt_tokens']
        assert row['prompt_tokens']+row['max_new_tokens']<=row['context_budget']
        assert tok.decode(row['output_ids'],skip_special_tokens=True)==row['raw_output']
        execution=None;error=None
        try:execution=grade(cases[row['task']],row['raw_output'])
        except (ValueError,SyntaxError) as exc:error=str(exc)
        assert error==row['error']
        assert execution==row['execution']
        assert bool(execution and execution['exit_code']==0)==row['success']
    summary={c:dict(n=18,success=sum(r['success'] for r in rows if r['condition']==c),
        executable=sum(r['execution'] is not None for r in rows if r['condition']==c),
        budget_reached=sum(r['budget_reached'] for r in rows if r['condition']==c))
        for c in sorted({r['condition'] for r in rows})}
    result=dict(records=90,audit_passed=True,summary=summary,
        note='public development; author-assigned relations; no independent generalization or structure control')
    (ROOT/'outputs/round185_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
