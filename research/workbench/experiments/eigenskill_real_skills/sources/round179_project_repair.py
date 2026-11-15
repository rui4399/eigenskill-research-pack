"""Frozen source container protocol, six existing development repairs, real BF16."""
import ast,hashlib,json,re,tempfile
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
from round173_cross_domain_projects import CASES,ROOT,test_source
from round172_isolated_python import execute

PROTOCOL='Repair solution.py. Return its complete Python source, either raw or in exactly one complete Python fenced block, with no surrounding explanation. Preserve public signatures. Do not access files, processes or network. Public regression tests below are part of this development task.\n'

def extract(raw):
    m=re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*',raw,re.S)
    source=m.group(1) if m else raw
    tree=ast.parse(source)
    allowed={'json','collections','math','itertools','functools','statistics','decimal'}
    forbidden={'open','exec','eval','compile','__import__','getattr','setattr','globals','locals','vars','input','breakpoint'}
    for n in ast.walk(tree):
        if isinstance(n,ast.Import) and any(x.name not in allowed for x in n.names):raise ValueError('import not allowed')
        if isinstance(n,ast.ImportFrom) and (n.level or n.module not in allowed):raise ValueError('import not allowed')
        if isinstance(n,ast.Name) and (n.id in forbidden or n.id.startswith('__')):raise ValueError('name not allowed')
        if isinstance(n,ast.Attribute) and n.attr.startswith('_'):raise ValueError('private attribute not allowed')
    return source

def grade(case,raw):
    source=extract(raw)
    with tempfile.TemporaryDirectory(prefix='r179-') as folder:
        p=Path(folder);(p/'solution.py').write_text(source);(p/'tests.py').write_text(test_source(case))
        return execute(p)

def main():
    out=ROOT/'outputs/round179_qwen25_project_repair.jsonl'
    if out.exists():raise FileExistsError(out)
    checks=[]
    for name,c in CASES.items():
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant]);assert (result['exit_code']==0)==(variant=='gold')
            checks.append(dict(task=name,variant=variant,result=result))
        assert grade(c,'```python\n'+c['gold']+'\n```')['exit_code']==0
    (ROOT/'outputs/round179_grader_validation.json').write_text(json.dumps(checks,indent=2))
    path='/home/rui/models/Qwen2.5-1.5B-Instruct'
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    cap=min(8192,AutoConfig.from_pretrained(path,local_files_only=True).max_position_embeddings)
    snap=ROOT/'data/cross_family_skill_snapshots'
    refs={d:(snap/s/'SKILL.md').read_text() for d,s in [('verification','verification-before-completion'),('property','property-based-testing'),('mcp','mcp-builder')]}
    manifest=dict(protocol=PROTOCOL,cases=CASES,references=refs,model=path,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),scope='six authored existing development projects, public tests, no independent relation review; two conditions, not full Skill matrix')
    prompts=[]
    for name,c in CASES.items():
        for condition,ref in [('none',''),('domain_skill',refs[c['domain']])]:
            user=PROTOCOL+'\nReference:\n'+ref+'\nTask:\n'+c['task']+'\nsolution.py:\n'+c['buggy']+'\nPublic regression tests:\n'+test_source(c)
            prompt=tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)
            n=len(tok(prompt,add_special_tokens=False).input_ids);assert n+768<=cap,(name,condition,n,cap)
            prompts.append((name,condition,user,prompt,n))
    out.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2))
    model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    with out.open('x') as f:
        for name,condition,user,prompt,n in prompts:
            encoded=tok(prompt,add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():ids=model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},do_sample=False,max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,n:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True);error=None;result=None
            try:result=grade(CASES[name],raw)
            except (ValueError,SyntaxError) as e:error=str(e)
            row=dict(task=name,condition=condition,user=user,prompt=prompt,prompt_tokens=n,context_budget=cap,max_new_tokens=768,output_ids=ids,raw_output=raw,error=error,execution=result,success=bool(result and result['exit_code']==0),budget_reached=len(ids)>=768,dtype='bfloat16',quantized=False,model=path)
            f.write(json.dumps(row)+'\n');f.flush();print(json.dumps({k:row[k] for k in ('task','condition','success','error','budget_reached')}),flush=True)

if __name__=='__main__':main()
