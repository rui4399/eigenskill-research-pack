"""Require terminal complete R191 artifacts; reconstruct and replay all grades."""
import argparse, hashlib, json
from pathlib import Path
from transformers import AutoTokenizer,AutoConfig
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round186_scenario_expansion import CASES as C186
from round179_project_repair import grade
from round183_input_preflight import MODELS,sha

def main():
    p=argparse.ArgumentParser();p.add_argument('--model',choices=MODELS,default='SmolLM2-1.7B-Instruct')
    name=p.parse_args().model
    path=ROOT/('outputs/round191_'+name+'_control_behavior.jsonl')
    meta=json.loads(path.with_suffix('.manifest.json').read_text())
    assert meta['model']==name and meta['dtype']=='bfloat16' and not meta['quantized']
    for filename,key in [('round191_control_behavior.py','runner_sha256'),('round179_project_repair.py','grader_sha256')]:
        assert hashlib.sha256((Path(__file__).parent/filename).read_bytes()).hexdigest()==meta[key]
    mp=ROOT/'data/round188_control_manifest_v2.json';manifest=json.loads(mp.read_text())
    assert hashlib.sha256(mp.read_bytes()).hexdigest()==meta['input_manifest_sha256']
    pre=json.loads((ROOT/'outputs/round188_control_preflight.json').read_text())
    assert pre['manifest_sha256']==meta['input_manifest_sha256']
    expected={(r['task'],r['condition']):r for r in pre['rows'] if r['model']==name}
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows)==len({(r['task'],r['condition']) for r in rows})==220
    assert {(r['task'],r['condition']) for r in rows}==expected.keys()
    tok=AutoTokenizer.from_pretrained('/home/rui/models/'+name,local_files_only=True)
    config=AutoConfig.from_pretrained('/home/rui/models/'+name,local_files_only=True)
    cap=min(8192,getattr(config,'text_config',config).max_position_embeddings)
    tasks={t['task']:t for t in manifest['tasks']};cases={**C171,**C173,**C181,**C186}
    for r in rows:
        e=expected[r['task'],r['condition']]
        assert r['model']==name and r['dtype']=='bfloat16' and not r['quantized']
        ref=manifest['references'][r['condition']]
        user='Reference (optional supporting material):\n'+ref+'\n\n'+tasks[r['task']]['presentation']
        assert user==r['user'] and sha(user)==e['user_sha256']
        assert tok.apply_chat_template([dict(role='user',content=user)],**e['template_kwargs'])==r['prompt']
        assert sha(r['prompt'])==e['prompt_sha256'] and sha(tok.chat_template)==e['template_sha256']
        assert len(tok(r['prompt'],add_special_tokens=False).input_ids)==r['prompt_tokens']==e['prompt_tokens']
        assert r['reference_tokens']==e['reference_tokens']==len(tok(ref,add_special_tokens=False).input_ids)
        assert r['max_new_tokens']==768 and r['prompt_tokens']+768<=r['context_budget']==cap
        assert len(r['output_ids'])<=768 and r['budget_reached']==(len(r['output_ids'])>=768)
        assert tok.decode(r['output_ids'],skip_special_tokens=True)==r['raw_output']
        result=None;error=None
        try:result=grade(cases[r['task']],r['raw_output'])
        except (ValueError,SyntaxError) as exc:error=str(exc)
        assert result==r['execution'] and error==r['error']
        assert bool(result and result['exit_code']==0)==r['success']
    summary={c:dict(n=22,success=sum(r['success'] for r in rows if r['condition']==c),
        executable=sum(r['execution'] is not None for r in rows if r['condition']==c),
        budget_reached=sum(r['budget_reached'] for r in rows if r['condition']==c)) for c in manifest['references']}
    result=dict(audit_passed=True,model=name,records=220,semantic_tasks=22,summary=summary,
        raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        limitations=['public development','independent relation review pending','structure controls not token-length matched'])
    target=ROOT/('outputs/round191_'+name+'_audit.json')
    target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':main()
