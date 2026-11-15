"""Read-only R251 integrity snapshot; paired estimates require all 780 cells."""
import argparse, hashlib, json
from pathlib import Path
from transformers import AutoTokenizer
from round171_real_projects import ROOT
from round183_input_preflight import MODELS, sha

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',choices=MODELS,required=True)
    p.add_argument('--require-complete',action='store_true');a=p.parse_args()
    source=ROOT/f'outputs/round251_{a.model}_acceptance_behavior.jsonl'
    meta=json.loads(source.with_suffix('.manifest.json').read_text())
    mp=ROOT/'data/round250_development_acceptance_v2.json'
    manifest=json.loads(mp.read_text());digest=hashlib.sha256(mp.read_bytes()).hexdigest()
    assert digest==meta['input_manifest_sha256']
    for filename,key in [('round251_acceptance_behavior.py','runner_sha256'),('round179_project_repair.py','grader_sha256')]:
        assert hashlib.sha256((Path(__file__).parent/filename).read_bytes()).hexdigest()==meta[key]
    gate=json.loads((ROOT/'outputs/round250_complete_input_preflight.json').read_text())
    assert gate['manifest_sha256']==digest
    expected={(r['task'],r['condition']):r for r in gate['rows'] if r['model']==a.model}
    # Capture only complete lines. An actively appended final partial line is not corruption.
    captured=source.read_bytes();parts=captured.split(b'\n')
    assert parts[-1]==b'' or not a.require_complete,'Incomplete trailing record'
    rows=[json.loads(line) for line in parts[:-1] if line]
    assert len(rows)==len({(r['task'],r['condition']) for r in rows})
    tok=AutoTokenizer.from_pretrained('/home/rui/models/'+a.model,local_files_only=True)
    tasks={t['task']:t for t in manifest['tasks']}
    for r in rows:
        e=expected[r['task'],r['condition']]
        assert r['model']==a.model and r['dtype']=='bfloat16' and not r['quantized']
        assert r['acceptance_version']=='development-v2-r250' and r['input_manifest_sha256']==digest
        user='Reference (optional supporting material):\n'+manifest['references'][r['condition']]+'\n\n'+tasks[r['task']]['presentation']
        assert user==r['user'] and sha(user)==e['user_sha256']
        prompt=tok.apply_chat_template([dict(role='user',content=user)],**e['template_kwargs'])
        assert prompt==r['prompt'] and sha(prompt)==e['prompt_sha256']==r['prompt_sha256']
        assert sha(tok.chat_template)==e['template_sha256']
        assert len(tok(prompt,add_special_tokens=False).input_ids)==r['prompt_tokens']==e['prompt_tokens']
        assert r['max_new_tokens']==768 and r['prompt_tokens']+768<=r['context_budget']==e['context_budget']
        assert len(r['output_ids'])<=768 and r['budget_reached']==(len(r['output_ids'])==768)
        assert tok.decode(r['output_ids'],skip_special_tokens=True)==r['raw_output']
        assert r['success']==bool(r['execution'] and r['execution']['exit_code']==0)
    complete=len(rows)==len(expected)==780
    if a.require_complete:assert complete,'Batch not complete; no final analysis permitted'
    result=dict(model=a.model,verified_records=len(rows),planned_records=780,complete=complete,
        completed_tasks=sum(sum(r['task']==name for r in rows)==10 for name in tasks),
        input_manifest_sha256=digest,captured_bytes=len(captured),captured_sha256=hashlib.sha256(captured).hexdigest(),
        checks='Prompt/template/token decoding/length/hashes/score consistency; no grader replay',
        scope='Public authored development; relation and scene independence unreviewed')
    if complete:
        cells={(r['task'],r['condition']):r for r in rows}
        result['summary']={c:dict(n=78,success=sum(cells[t,c]['success'] for t in tasks),
            budget_reached=sum(cells[t,c]['budget_reached'] for t in tasks),
            submission_rejected=sum(cells[t,c]['error'] is not None for t in tasks),
            execution_failed=sum(cells[t,c]['execution'] is not None and not cells[t,c]['success'] for t in tasks)) for c in manifest['references']}
        result['paired_vs_format']={c:dict(repaired=sum(cells[t,c]['success'] and not cells[t,'format-control']['success'] for t in tasks),
            regressed=sum(not cells[t,c]['success'] and cells[t,'format-control']['success'] for t in tasks)) for c in manifest['references'] if c!='format-control'}
    target=ROOT/f'outputs/round252_{a.model}_integrity_snapshot.json'
    target.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
