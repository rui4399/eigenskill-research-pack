"""Real BF16 development matrix on frozen R182 presentation, R183 input gate."""
import hashlib,json
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round179_project_repair import grade
from round183_input_preflight import SKILLS,sha

def main():
    name='OLMo-2-0425-1B-Instruct'; path='/home/rui/models/'+name
    out=ROOT/'outputs/round185_qwen25_development_matrix.jsonl'
    if out.exists():raise FileExistsError(out)
    cases={**C171,**C173,**C181}
    manifest_path=ROOT/'data/round182_development_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    pre=json.loads((ROOT/'outputs/round183_input_preflight.json').read_text())
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest()==pre['manifest_sha256']
    refs={s:(ROOT/'data/cross_family_skill_snapshots'/s/'SKILL.md').read_text() for s in SKILLS}
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    assert sha(tok.chat_template)==pre['templates'][name]
    expected={(r['task'],r['condition']):r for r in pre['rows'] if r['model']==name}
    jobs=[]
    for task in manifest['tasks']:
        for condition,ref in [('none','')]+list(refs.items()):
            user='Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
            e=expected[(task['task'],condition)]
            prompt=tok.apply_chat_template([dict(role='user',content=user)],**e['template_kwargs'])
            assert sha(prompt)==e['prompt_sha256'] and sha(user)==e['user_sha256']
            assert len(tok(prompt,add_special_tokens=False).input_ids)==e['prompt_tokens']
            jobs.append((task['task'],condition,user,prompt,e))
    assert len(jobs)==90
    out.with_suffix('.manifest.json').write_text(json.dumps(dict(model=path,dtype='bfloat16',quantized=False,
        runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        grader_sha256=hashlib.sha256((Path(__file__).parent/'round179_project_repair.py').read_bytes()).hexdigest(),
        input_manifest_sha256=pre['manifest_sha256'],template_sha256=pre['templates'][name],
        scope='18 public development repairs; five conditions; no independent review; no structure control'),indent=2))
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
                prompt_tokens=e['prompt_tokens'],context_budget=e['context_budget'],max_new_tokens=768,
                raw_output=raw,output_ids=ids,budget_reached=len(ids)>=768,execution=result,error=error,
                success=bool(result and result['exit_code']==0),dtype='bfloat16',quantized=False)
            f.write(json.dumps(row)+'\n');f.flush()
            print(json.dumps({k:row[k] for k in ['task','condition','success','budget_reached']}),flush=True)

if __name__=='__main__':main()
