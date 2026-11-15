import json,hashlib
from pathlib import Path
from transformers import AutoTokenizer
from round178_callable_tests import ROOT,CASES,PROTOCOL
from round176_test_protocol import grade,extract

def main():
    out=ROOT/'outputs/round178_smol_callable_tests.jsonl'
    rows=[json.loads(x) for x in out.read_text().splitlines()];assert len(rows)==8
    assert len({(r['task'],r['condition']) for r in rows})==8
    manifest=json.loads(out.with_suffix('.manifest.json').read_text())
    runner=ROOT/'sources/round178_callable_tests.py'
    assert hashlib.sha256(runner.read_bytes()).hexdigest()==manifest['runner_sha256']
    previous=json.loads((ROOT/'outputs/round177_qwen25_callable_tests.manifest.json').read_text())
    for key in ('protocol','tasks','references'):assert manifest[key]==previous[key]
    tok=AutoTokenizer.from_pretrained(rows[0]['model'],local_files_only=True)
    assert hashlib.sha256(tok.chat_template.encode()).hexdigest()==manifest['template_sha256']
    summaries=[]
    for r in rows:
        user=PROTOCOL+'\nReference:\n'+manifest['references'][r['condition']]+'\nActual task:\n'+CASES[r['task']]['task']
        assert user==r['user']
        assert tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)==r['prompt']
        assert len(tok(r['prompt'],add_special_tokens=False).input_ids)==r['prompt_tokens']
        assert r['prompt_tokens']+r['max_new_tokens']<=r['context_budget']
        assert tok.decode(r['output_ids'],skip_special_tokens=True)==r['raw_output']
        if r['result'] is not None:assert grade(CASES[r['task']],extract(r['raw_output']))==r['result']
        result=r['result']
        summaries.append(dict(task=r['task'],condition=r['condition'],success=r['success'],error=r['error'],good=bool(result and result['good_accepted_and_called']),killed=result['mutants_killed'] if result else None,called=bool(result and all(t['detail'] and t['detail']['calls']>0 for t in result['trials']))))
    summary=dict(audit_passed=True,model_generations=8,semantic_scenes=2,independently_reviewed=0,successes=sum(r['success'] for r in rows),budget_exhaustions=sum(r['budget_reached'] for r in rows),prompt_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)],records=summaries)
    (ROOT/'outputs/round178_audit.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':main()

