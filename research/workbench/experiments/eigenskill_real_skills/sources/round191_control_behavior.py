"""Frozen R188 controls: actual serial BF16 generation, no truncation."""
import argparse, hashlib, json
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoConfig, AutoModelForCausalLM
from round171_real_projects import ROOT, CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round186_scenario_expansion import CASES as C186
from round179_project_repair import grade
from round183_input_preflight import MODELS, sha

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',choices=MODELS,default='SmolLM2-1.7B-Instruct')
    args=parser.parse_args(); name=args.model
    out=ROOT/('outputs/round191_'+name+'_control_behavior.jsonl')
    meta=out.with_suffix('.manifest.json')
    assert not out.exists() and not meta.exists(), 'Refuse overwrite or implicit restart'
    manifest_path=ROOT/'data/round188_control_manifest_v2.json'
    manifest=json.loads(manifest_path.read_text())
    pre=json.loads((ROOT/'outputs/round188_control_preflight.json').read_text())
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest()==pre['manifest_sha256']
    expected={(r['task'],r['condition']):r for r in pre['rows'] if r['model']==name}
    cases={**C171,**C173,**C181,**C186}
    path='/home/rui/models/'+name
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    config=AutoConfig.from_pretrained(path,local_files_only=True)
    cap=min(8192,getattr(config,'text_config',config).max_position_embeddings)
    jobs=[]
    for task in manifest['tasks']:
        for condition,ref in manifest['references'].items():
            e=expected[task['task'],condition]
            user='Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
            prompt=tok.apply_chat_template([dict(role='user',content=user)],**e['template_kwargs'])
            assert sha(user)==e['user_sha256'] and sha(prompt)==e['prompt_sha256']
            assert sha(tok.chat_template)==e['template_sha256']
            n=len(tok(prompt,add_special_tokens=False).input_ids)
            assert n==e['prompt_tokens'] and n+768<=cap==e['context_budget']
            jobs.append((task['task'],condition,user,prompt,e))
    assert len(jobs)==220 and len(cases)==22
    meta.write_text(json.dumps(dict(model=name,dtype='bfloat16',quantized=False,
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        grader_sha256=hashlib.sha256((Path(__file__).parent/'round179_project_repair.py').read_bytes()).hexdigest(),
        input_manifest_sha256=pre['manifest_sha256'],jobs=220,semantic_tasks=22,
        scope='public development; independent relation review pending; controls not token-length matched'),indent=2)+'\n')
    model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.bfloat16,
        device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    assert all(p.dtype==torch.bfloat16 for p in model.parameters() if p.is_floating_point())
    with out.open('x') as f:
        for task,condition,user,prompt,e in jobs:
            enc=tok(prompt,add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():
                ids=model.generate(**{k:v.to('cuda:0') for k,v in enc.items()},do_sample=False,
                    max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,e['prompt_tokens']:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True); result=None;error=None
            try:result=grade(cases[task],raw)
            except (ValueError,SyntaxError) as exc:error=str(exc)
            row=dict(task=task,condition=condition,model=name,user=user,prompt=prompt,
                prompt_tokens=e['prompt_tokens'],reference_tokens=e['reference_tokens'],
                context_budget=cap,max_new_tokens=768,raw_output=raw,output_ids=ids,
                budget_reached=len(ids)>=768,execution=result,error=error,
                success=bool(result and result['exit_code']==0),dtype='bfloat16',quantized=False)
            f.write(json.dumps(row)+'\n');f.flush()
            print(json.dumps({k:row[k] for k in ['task','condition','success','budget_reached']}),flush=True)

if __name__=='__main__':main()
