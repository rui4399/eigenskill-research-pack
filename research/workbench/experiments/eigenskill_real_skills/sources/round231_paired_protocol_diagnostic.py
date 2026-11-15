"""Paired development diagnostic for R230; refuse concurrent inference."""
import argparse,hashlib,json,os
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
from round171_real_projects import ROOT,CASES
from round183_input_preflight import MODELS,sha
from round179_project_repair import grade

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',choices=MODELS,required=True)
    parser.add_argument('--preflight-only',action='store_true')
    args=parser.parse_args()
    old=json.loads((ROOT/'data/round226_development_manifest.json').read_text())
    new=json.loads((ROOT/'data/round230_development_manifest.json').read_text())
    audit=json.loads((ROOT/'outputs/round230_instruction_consistency.json').read_text())
    selected=[c['task'] for c in audit['changes']]
    assert len(selected)==4
    modelpath='/home/rui/models/'+args.model
    tok=AutoTokenizer.from_pretrained(modelpath,local_files_only=True)
    config=AutoConfig.from_pretrained(modelpath,local_files_only=True)
    cap=min(8192,getattr(config,'text_config',config).max_position_embeddings)
    kwargs=dict(tokenize=False,add_generation_prompt=True)
    if args.model.startswith('Qwen3'):kwargs['enable_thinking']=False
    jobs=[]
    for name in selected:
        for condition,ref in old['references'].items():
            for version,manifest in [('original',old),('revised',new)]:
                task=next(t for t in manifest['tasks'] if t['task']==name)
                assert sha(task['presentation'])==task['presentation_sha256']
                user='Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
                prompt=tok.apply_chat_template([dict(role='user',content=user)],**kwargs)
                assert user.strip() in prompt
                n=len(tok(prompt,add_special_tokens=False).input_ids)
                assert n+768<=cap
                jobs.append(dict(task=name,condition=condition,version=version,user=user,prompt=prompt,
                    prompt_tokens=n,prompt_sha256=sha(prompt),context_budget=cap,max_new_tokens=768))
    assert len(jobs)==80
    if args.preflight_only:
        print(json.dumps(dict(model=args.model,jobs=80,complete_input=True,max_prompt=max(j['prompt_tokens'] for j in jobs),model_generations=0)))
        return
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
        try:argv=(proc/'cmdline').read_bytes().split(b'\0')
        except OSError:continue
        assert not any(Path(a.decode()).name in ('round191_control_behavior.py','round205_serial_matrix.py','round231_paired_protocol_diagnostic.py') for a in argv if a),'Frozen batch still active'
    out=ROOT/('outputs/round231_'+args.model+'_paired_protocol.jsonl')
    meta=out.with_suffix('.manifest.json')
    assert not out.exists() and not meta.exists(),'Never overwrite or implicitly restart'
    meta.write_text(json.dumps(dict(model=args.model,jobs=80,scope='paired public development diagnostic, not independent replication',
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        manifests={v:hashlib.sha256((ROOT/f'data/round{r}_development_manifest.json').read_bytes()).hexdigest() for v,r in [('original',226),('revised',230)]},
        jobs_preflight=jobs),indent=2)+'\n')
    model=AutoModelForCausalLM.from_pretrained(modelpath,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    assert all(p.dtype==torch.bfloat16 for p in model.parameters() if p.is_floating_point())
    with out.open('x') as stream:
        for job in jobs:
            enc=tok(job['prompt'],add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():
                ids=model.generate(**{k:v.to('cuda:0') for k,v in enc.items()},do_sample=False,max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,job['prompt_tokens']:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True);result=None;error=None
            try:result=grade(CASES[job['task']],raw)
            except (ValueError,SyntaxError) as exc:error=str(exc)
            row=dict(**job,model=args.model,dtype='bfloat16',quantized=False,raw_output=raw,output_ids=ids,
                budget_reached=len(ids)>=768,execution=result,error=error,success=bool(result and result['exit_code']==0))
            stream.write(json.dumps(row)+'\n');stream.flush()
            print(json.dumps({k:row[k] for k in ('task','condition','version','success')}),flush=True)
if __name__=='__main__':main()
