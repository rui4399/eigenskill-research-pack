"""Serial BF16 public development batch bound to R250 acceptance v2."""
import argparse, hashlib, json, os
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from round171_real_projects import ROOT
from round179_project_repair import grade
from round183_input_preflight import MODELS, sha

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--model', choices=MODELS, required=True)
    p.add_argument('--preflight-only', action='store_true')
    a=p.parse_args()
    path=ROOT/'data/round250_development_acceptance_v2.json'
    manifest=json.loads(path.read_text())
    gate=json.loads((ROOT/'outputs/round250_complete_input_preflight.json').read_text())
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==gate['manifest_sha256']
    cases={c['task']:c for c in manifest['supplementary_contracts']}
    expected={(r['task'],r['condition']):r for r in gate['rows'] if r['model']==a.model}
    tok=AutoTokenizer.from_pretrained('/home/rui/models/'+a.model,local_files_only=True)
    jobs=[]
    for task in manifest['tasks']:
        assert sha(task['presentation'])==task['presentation_sha256']
        for condition,ref in manifest['references'].items():
            e=expected[task['task'],condition]
            user='Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
            prompt=tok.apply_chat_template([dict(role='user',content=user)],**e['template_kwargs'])
            assert sha(user)==e['user_sha256'] and sha(prompt)==e['prompt_sha256']
            assert sha(tok.chat_template)==e['template_sha256']
            n=len(tok(prompt,add_special_tokens=False).input_ids)
            assert n==e['prompt_tokens'] and n+768<=e['context_budget']
            assert user.strip() in prompt
            jobs.append(dict(task=task['task'],condition=condition,user=user,prompt=prompt,**{k:e[k] for k in ('prompt_tokens','context_budget','reference_tokens','prompt_sha256')}))
    assert len(jobs)==780 and len(cases)==78
    if a.preflight_only:
        print(json.dumps(dict(model=a.model,jobs=len(jobs),manifest_sha256=digest,model_generations=0)));return
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
        try:argv=(proc/'cmdline').read_bytes().split(b'\0')
        except OSError:continue
        assert not any(Path(x.decode(errors='replace')).name in ('round191_control_behavior.py','round205_serial_matrix.py','round231_paired_protocol_diagnostic.py','round240_boundary_diagnostic.py',Path(__file__).name) for x in argv if x),'Another research batch is active'
    assert torch.cuda.is_available()
    out=ROOT/f'outputs/round251_{a.model}_acceptance_behavior.jsonl'
    meta=out.with_suffix('.manifest.json')
    assert not out.exists() and not meta.exists(),'Refuse overwrite or implicit restart'
    meta.write_text(json.dumps(dict(model=a.model,jobs=780,semantic_tasks=78,dtype='bfloat16',quantized=False,input_manifest_sha256=digest,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),grader_sha256=hashlib.sha256((Path(__file__).parent/'round179_project_repair.py').read_bytes()).hexdigest(),scope='Authored public development; relation review pending; not independent replication'),indent=2)+'\n')
    model=AutoModelForCausalLM.from_pretrained('/home/rui/models/'+a.model,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    assert all(v.dtype==torch.bfloat16 for v in model.parameters() if v.is_floating_point())
    with out.open('x') as f:
        for job in jobs:
            enc=tok(job['prompt'],add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():
                ids=model.generate(**{k:v.to('cuda:0') for k,v in enc.items()},do_sample=False,max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,job['prompt_tokens']:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True);result=None;error=None
            try:result=grade(cases[job['task']],raw)
            except (ValueError,SyntaxError) as exc:error=str(exc)
            row=dict(**job,model=a.model,input_manifest_sha256=digest,acceptance_version='development-v2-r250',dtype='bfloat16',quantized=False,max_new_tokens=768,raw_output=raw,output_ids=ids,budget_reached=len(ids)>=768,execution=result,error=error,success=bool(result and result['exit_code']==0))
            f.write(json.dumps(row)+'\n');f.flush()
            print(json.dumps({k:row[k] for k in ('task','condition','success','budget_reached')}),flush=True)
    print(json.dumps(dict(completed=True,records=len(jobs))),flush=True)

if __name__=='__main__':main()
