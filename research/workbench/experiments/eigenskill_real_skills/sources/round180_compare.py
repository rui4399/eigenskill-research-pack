import json
from round180_project_repair import ROOT

def main():
    stats={}
    for name,file in [('Qwen2.5-1.5B','round179_qwen25_project_repair'),('SmolLM2-1.7B','round180_smol_project_repair')]:
        rows=[json.loads(x) for x in (ROOT/'outputs'/f'{file}.jsonl').read_text().splitlines()]
        assert len(rows)==12
        stats[name]={c:dict(success=sum(r['success'] for r in rows if r['condition']==c),accepted=sum(r['execution'] is not None for r in rows if r['condition']==c),budget=sum(r['budget_reached'] for r in rows if r['condition']==c)) for c in ('none','domain_skill')}
    (ROOT/'outputs/round180_cross_model_comparison.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(json.dumps(stats))

if __name__=='__main__':main()
