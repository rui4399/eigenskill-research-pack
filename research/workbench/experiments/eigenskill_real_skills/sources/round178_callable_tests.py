"""New development scenes with explicit callable-test contract; BF16 inference."""
import hashlib,json
from pathlib import Path
import torch
from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
from round175_test_generation import ROOT
from round176_test_protocol import extract,grade

CASES={
 'half-open-overlap':dict(task='fn(a,b) accepts nonempty half-open integer intervals as two-element tuples (start,end), start<end. Return True exactly when they share a point. Touching endpoints do not overlap. Negative endpoints are valid. Write tests of fn.',
 good=['def target(a,b):\n    return max(a[0],b[0]) < min(a[1],b[1])\n','def target(a,b):\n    return a[0]<b[1] and b[0]<a[1]\n'],
 bad=['def target(a,b):\n    return max(a[0],b[0]) <= min(a[1],b[1])\n','def target(a,b):\n    return a[0]<=b[0]<a[1]\n','def target(a,b):\n    return True\n','def target(a,b):\n    return False\n'],
 gold='def check(fn):\n    for a,b,expected in [((0,2),(2,5),False),((0,5),(1,2),True),((1,2),(0,5),True),((-5,-2),(-3,0),True),((0,1),(3,4),False)]:\n        assert fn(a,b) == expected\n'),
 'run-length-encoding':dict(task='fn(text) accepts a string and returns a list of (character,count) tuples for consecutive runs in original order. Count is a positive integer. Empty string returns []. Separate runs of the same character must stay separate. Case and whitespace are significant. Write tests of fn.',
 good=['def target(s):\n    out=[]\n    for c in s:\n        if out and out[-1][0]==c: out[-1]=(c,out[-1][1]+1)\n        else: out.append((c,1))\n    return out\n','def target(s):\n    from itertools import groupby\n    return [(c,len(list(g))) for c,g in groupby(s)]\n'],
 bad=['def target(s):\n    return [(c,s.count(c)) for c in dict.fromkeys(s)]\n','def target(s):\n    return [(c,1) for c in s]\n','def target(s):\n    return []\n','def target(s):\n    from itertools import groupby\n    return [(c,len(list(g))) for c,g in groupby(s.lower().replace(" ",""))]\n'],
 gold='def check(fn):\n    assert fn("")==[]\n    assert fn("aaabb aA")==[("a",3),("b",2),(" ",1),("a",1),("A",1)]\n    assert fn("aba")==[("a",1),("b",1),("a",1)]\n')}

PROTOCOL='''Return only complete Python source or one complete Python fenced block defining check(fn).
We call check(fn) once with an unknown implementation. INSIDE check, call fn on concrete inputs and assert its outputs against expected values. Do not implement a replacement function. Do not return an unexecuted wrapper. Do not catch AssertionError: faulty behavior must fail.
Example for an unrelated function whose specification is "double an integer":
def check(fn):
    assert fn(3) == 6
    assert fn(-2) == -4
The actual task below has a DIFFERENT specification. Use only standard Python and math/itertools/collections/functools/random/statistics if needed. No filesystem, introspection, private attributes or dynamic evaluation.
'''

def main():
    out=ROOT/'outputs/round178_smol_callable_tests.jsonl'
    if out.exists():raise FileExistsError(out)
    validation=[]
    for name,case in CASES.items():
        p=ROOT/'data/round177_callable_tests'/name;p.mkdir(parents=True,exist_ok=True);(p/'TASK.md').write_text(case['task']+'\n')
        for kind,source in [('gold',case['gold']),('vacuous','def check(fn):\n    pass\n'),('reject','def check(fn):\n    assert False\n')]:
            result=grade(case,extract(source));assert result['success']==(kind=='gold')
            validation.append(dict(task=name,kind=kind,result=result))
    (ROOT/'outputs/round178_grader_validation.json').write_text(json.dumps(validation,indent=2))
    path='/home/rui/models/SmolLM2-1.7B-Instruct';tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    cap=min(8192,AutoConfig.from_pretrained(path,local_files_only=True).max_position_embeddings)
    snap=ROOT/'data/cross_family_skill_snapshots'
    conditions={'none':'','structure':'Organize tests clearly. Return a complete check(fn) function.', 'property':(snap/'property-based-testing/SKILL.md').read_text(),'alternative':(snap/'verification-before-completion/SKILL.md').read_text()}
    manifest=dict(protocol=PROTOCOL,tasks={k:v['task'] for k,v in CASES.items()},references=conditions,runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),scope='new authored development probes, not independently reviewed; two scenes; greedy BF16; no training')
    out.with_suffix('.manifest.json').write_text(json.dumps(manifest,indent=2))
    model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    with out.open('x') as f:
        for name,case in CASES.items():
            for condition,ref in conditions.items():
                user=PROTOCOL+'\nReference:\n'+ref+'\nActual task:\n'+case['task']
                prompt=tok.apply_chat_template([{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)
                encoded=tok(prompt,add_special_tokens=False,return_tensors='pt');n=encoded.input_ids.shape[1];assert n+768<=cap
                with torch.inference_mode():ids=model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},max_new_tokens=768,do_sample=False,pad_token_id=tok.eos_token_id)[0,n:].tolist()
                raw=tok.decode(ids,skip_special_tokens=True);error=None;result=None
                try:result=grade(case,extract(raw))
                except (ValueError,SyntaxError) as exc:error=str(exc)
                row=dict(task=name,condition=condition,model=path,dtype='bfloat16',quantized=False,user=user,prompt=prompt,prompt_tokens=n,context_budget=cap,max_new_tokens=768,output_ids=ids,raw_output=raw,error=error,result=result,success=bool(result and result['success']),budget_reached=len(ids)>=768)
                f.write(json.dumps(row)+'\n');f.flush();print(json.dumps({k:row[k] for k in ('task','condition','success','error','budget_reached')}),flush=True)

if __name__=='__main__':main()

