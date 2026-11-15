"""Real BF16 source-repair calibration; execute submissions through namespaces."""
import ast, hashlib, json, tempfile
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoConfig
from round171_real_projects import ROOT, CASES, test_source
from round172_isolated_python import execute

def main():
    out=ROOT/'outputs'/'round172_qwen25_source_repair.jsonl'
    if out.exists():raise FileExistsError(out)
    model_path='/home/rui/models/Qwen2.5-1.5B-Instruct'
    tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
    capacity=min(AutoConfig.from_pretrained(model_path,local_files_only=True).max_position_embeddings,8192)
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,dtype=torch.bfloat16,
        device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    with out.open('x') as f:
        for name,case in CASES.items():
            user=('Repair solution.py. Return only the complete Python source, no Markdown or explanation. '
                'Preserve the public function signature. No filesystem, process or network operations are needed.\n'
                +case['task']+'\nsolution.py:\n'+case['buggy']+'\nPublic regression tests:\n'+test_source(case))
            messages=[{'role':'user','content':user}]
            prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
            encoded=tok(prompt,add_special_tokens=False,return_tensors='pt'); n=encoded.input_ids.shape[1]
            assert n+512<=capacity
            with torch.inference_mode():
                ids=model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},do_sample=False,
                    max_new_tokens=512,pad_token_id=tok.eos_token_id)[0,n:].tolist()
            source=tok.decode(ids,skip_special_tokens=True)
            result=None; error=None
            try:
                ast.parse(source)
                with tempfile.TemporaryDirectory(prefix='eigenskill-submission-') as folder:
                    p=Path(folder); (p/'solution.py').write_text(source); (p/'tests.py').write_text(test_source(case))
                    result=execute(p)
            except SyntaxError as exc:error=str(exc)
            row=dict(task=name,condition='none',model=model_path,dtype='bfloat16',quantized=False,
                prompt=prompt,prompt_tokens=n,context_budget=capacity,max_new_tokens=512,
                output_ids=ids,source=source,parse_error=error,execution=result,
                success=result is not None and result['exit_code']==0,
                tests_sha256=hashlib.sha256(test_source(case).encode()).hexdigest())
            f.write(json.dumps(row)+'\n');f.flush()
            print(json.dumps(dict(task=name,success=row['success'],parse_error=error)),flush=True)
    meta=dict(model=model_path,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),
        scope='four public-test development source repairs; no Skill comparison, not unseen benchmark')
    out.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2))

if __name__=='__main__':main()
