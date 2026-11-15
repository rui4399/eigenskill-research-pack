"""Descriptive frozen-protocol comparison; two development scenes, no inference."""
import json
from round177_callable_tests import ROOT

def main():
    models={}
    for label,file in [('Qwen2.5-1.5B','round177_qwen25_callable_tests'),('SmolLM2-1.7B','round178_smol_callable_tests')]:
        rows=[json.loads(s) for s in (ROOT/f'outputs/{file}.jsonl').read_text().splitlines()]
        assert len(rows)==8 and len({(r['task'],r['condition']) for r in rows})==8
        records=[]
        for r in rows:
            result=r['result']
            records.append(dict(task=r['task'],condition=r['condition'],success=r['success'],budget_reached=r['budget_reached'],error=r['error'],executed=result is not None,good_preserved=bool(result and result['good_accepted_and_called']),mutants_killed=result['mutants_killed'] if result else None,calls=[t['detail']['calls'] if t['detail'] else None for t in result['trials']] if result else None))
        models[label]=dict(generations=8,successes=sum(r['success'] for r in rows),budget_exhaustions=sum(r['budget_reached'] for r in rows),executed_submissions=sum(r['result'] is not None for r in rows),prompt_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)],conditions={c:dict(n=2,successes=sum(r['success'] for r in rows if r['condition']==c)) for c in ('none','structure','property','alternative')},records=records)
    output=dict(scope='two authored development scenes; not independently reviewed; descriptive only; no family-level causal inference',models=models)
    (ROOT/'outputs/round178_cross_model_comparison.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output))

if __name__=='__main__':main()
