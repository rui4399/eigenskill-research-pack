"""New authored calibration candidates, not independent benchmark evidence.

Default: validate frozen interfaces and authored acceptance tests, no inference.
--model NAME --preflight: tokenizer only. --model NAME --run: real BF16.
Never regrades or changes R251. No heuristic code repair or multiple-block choice.
"""
import argparse, ast, hashlib, json, re, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VERSION='r269-interface-v4'
BASE='Implement the complete solution.py preserving the specified function signature. Do not access files, processes or network. '
INTERFACES={
 'strict':BASE+'Return raw Python source or exactly one Python fenced block, without any surrounding text.',
 'canonical':BASE+'Return raw Python source OR exactly one complete Python fenced block. Optional explanation outside that block is permitted. Multiple or incomplete blocks are rejected.'}

# Four domains, four distinct contracts each. Labels are provisional, not reviewed.
SPECS=[
 ('debugging','cal267-stable-unique','stable_unique(xs)','Return first occurrence of each integer, preserving order.', 'return list(dict.fromkeys(xs))', 'return sorted(set(xs))', 'assert solution.stable_unique([3,1,3,2]) == [3,1,2]\nassert solution.stable_unique([])==[]'),
 ('debugging','cal267-negative-index','lookup(xs,i)','Return xs[i] only for 0 <= i < len(xs), otherwise None.', 'return xs[i] if 0 <= i < len(xs) else None','return xs[i] if i < len(xs) else None','assert solution.lookup([7],-1) is None\nassert solution.lookup([7],0)==7\nassert solution.lookup([],0) is None'),
 ('debugging','cal267-chunk-tail','chunks(xs,n)','Split a list into consecutive chunks of size n, retaining the short tail. n is positive.', 'return [xs[i:i+n] for i in range(0,len(xs),n)]','return [xs[i:i+n] for i in range(0,len(xs)-n+1,n)]','assert solution.chunks([1,2,3],2)==[[1,2],[3]]\nassert solution.chunks([],3)==[]'),
 ('debugging','cal267-zero-value','resolve(mapping,key,fallback)','Return stored value if key exists, even when falsy; otherwise fallback.', 'return mapping[key] if key in mapping else fallback','return mapping.get(key) or fallback','assert solution.resolve({"x":0},"x",9)==0\nassert solution.resolve({},"x",9)==9'),
 ('verification','cal267-expiring-evidence','current(evidence,now)','Evidence has expires and revoked fields. Accept iff now < expires and not revoked.', 'return now < evidence["expires"] and not evidence["revoked"]','return now <= evidence["expires"] and not evidence["revoked"]','assert solution.current({"expires":5,"revoked":False},5) is False\nassert solution.current({"expires":5,"revoked":False},4) is True\nassert solution.current({"expires":5,"revoked":True},4) is False'),
 ('verification','cal267-artifact-set','complete(required,produced)','Accept iff every required identifier occurs in produced. Extra produced identifiers are allowed.', 'return set(required) <= set(produced)','return len(required)==len(produced)','assert solution.complete(["a"],["b"]) is False\nassert solution.complete(["a"],["a","b"]) is True\nassert solution.complete([],[]) is True'),
 ('verification','cal267-unanimous-votes','approved(votes)','Accept only a nonempty list whose every string equals APPROVE.', 'return bool(votes) and all(v=="APPROVE" for v in votes)','return all(v=="APPROVE" for v in votes)','assert solution.approved([]) is False\nassert solution.approved(["APPROVE"]) is True\nassert solution.approved(["APPROVE","WAIT"]) is False'),
 ('verification','cal267-evidence-digest','matches(expected,observed)','Accept exact case-sensitive digest equality; neither argument may be empty.', 'return bool(expected) and bool(observed) and expected==observed','return expected.lower()==observed.lower()','assert solution.matches("Ab","ab") is False\nassert solution.matches("","") is False\nassert solution.matches("Ab","Ab") is True'),
 ('property','cal267-rotation-property','rotation(a,b)','Accept iff b is a cyclic rotation of a, preserving order and duplicates. Empty lists match.', 'return len(a)==len(b) and (not a or any(a[i:]+a[:i]==b for i in range(len(a))))','return sorted(a)==sorted(b)','assert solution.rotation([1,2,3,4],[1,3,2,4]) is False\nassert solution.rotation([1,2,3],[2,3,1]) is True\nassert solution.rotation([],[]) is True'),
 ('property','cal267-prefix-property','prefix(a,b)','Accept iff a is a prefix of b.', 'return b[:len(a)]==a','return all(x in b for x in a)','assert solution.prefix([2],[1,2]) is False\nassert solution.prefix([],[1]) is True\nassert solution.prefix([1,2],[1]) is False'),
 ('property','cal267-idempotence-witness','idempotent(once,twice)','The lists record output after applying a transform once and twice. Accept exact equality including order.', 'return once==twice','return set(once)==set(twice)','assert solution.idempotent([1,2],[2,1]) is False\nassert solution.idempotent([1,1],[1]) is False\nassert solution.idempotent([],[]) is True'),
 ('property','cal267-inverse-witness','roundtrip(original,recovered)','Accept exact string recovery including whitespace and case.', 'return original==recovered','return original.strip().lower()==recovered.strip().lower()','assert solution.roundtrip(" A","a") is False\nassert solution.roundtrip(" A"," A") is True'),
 ('mcp','cal267-request-id','reply(request_id,value)','Return a JSON-RPC success object with jsonrpc 2.0, original id and result. Preserve id type.', 'return {"jsonrpc":"2.0","id":request_id,"result":value}','return {"jsonrpc":"2.0","id":str(request_id),"result":value}','assert solution.reply(7,None)=={"jsonrpc":"2.0","id":7,"result":None}\nassert solution.reply("x",0)["id"]=="x"'),
 ('mcp','cal267-tool-error-flag','tool_error(message)','Return content containing one text block and isError True.', 'return {"content":[{"type":"text","text":message}],"isError":True}','return {"content":[{"type":"text","text":message}],"isError":False}','assert solution.tool_error("bad")=={"content":[{"type":"text","text":"bad"}],"isError":True}'),
 ('mcp','cal267-cursor-presence','has_next(cursor)','None means no next page. All other strings, including empty string, denote a cursor.', 'return cursor is not None','return bool(cursor)','assert solution.has_next("") is True\nassert solution.has_next(None) is False\nassert solution.has_next("n") is True'),
 ('mcp','cal267-notification','notification(method,params)','Return JSON-RPC notification with jsonrpc, method, params and no id key.', 'return {"jsonrpc":"2.0","method":method,"params":params}','return {"jsonrpc":"2.0","method":method,"params":params,"id":None}','assert solution.notification("ping",{})=={"jsonrpc":"2.0","method":"ping","params":{}}'),
]

def sha(b):return hashlib.sha256(b).hexdigest()
def tasks():
    return [dict(domain=d,task=n,signature=s,description=t,gold=f'def {s}:\n    {g}\n',mutant=f'def {s}:\n    {m}\n',hidden_tests=tests) for d,n,s,t,g,m,tests in SPECS]

def extract(raw,interface):
    # Same static policy as round179, without importing its GPU dependencies.
    def guarded_extract(text):
        m=re.fullmatch(r'\s*```(?:python)?\s*\n(.*?)\n```\s*',text,re.S)
        source=m.group(1) if m else text
        tree=ast.parse(source)
        allowed={'json','collections','math','itertools','functools','statistics','decimal'}
        forbidden={'open','exec','eval','compile','__import__','getattr','setattr','globals','locals','vars','input','breakpoint'}
        for n in ast.walk(tree):
            if isinstance(n,ast.Import) and any(a.name not in allowed for a in n.names):raise ValueError('import rejected')
            if isinstance(n,ast.ImportFrom) and (n.level or n.module not in allowed):raise ValueError('import rejected')
            if isinstance(n,ast.Name) and (n.id in forbidden or n.id.startswith('__')):raise ValueError('name rejected')
            if isinstance(n,ast.Attribute) and n.attr.startswith('_'):raise ValueError('attribute rejected')
        return source
    if interface=='strict':return guarded_extract(raw)
    # A valid whole Python program wins, including literal triple backticks in strings.
    # Only when whole-program parsing fails do we inspect an outer code fence.
    try:return guarded_extract(raw)
    except SyntaxError:pass
    except ValueError:raise
    # Count delimiter lines too: reject unmatched extra fences and mixed languages.
    delimiters=re.findall(r'^\s*```[^\n]*$',raw,re.M)
    blocks=list(re.finditer(r'^\s*```(?:python)?[ \t]*\n(.*?)^\s*```[ \t]*$',raw,re.M|re.S))
    if len(delimiters)!=2 or len(blocks)!=1:raise ValueError('canonical requires exactly one complete Python block')
    return guarded_extract(blocks[0].group(1))

def grade(task,raw,interface):
    from round172_isolated_python import execute
    result=dict(format_valid=False,execution_entered=False,execution_success=False,hidden_pass=False,error=None)
    try:source=extract(raw,interface)
    except (SyntaxError,ValueError) as e:result['error']=str(e);return result
    result['format_valid']=True
    with tempfile.TemporaryDirectory(prefix='r269-') as tmp:
        p=Path(tmp);(p/'solution.py').write_text(source)
        # Functional tests are withheld from model input, visible to researchers.
        (p/'tests.py').write_text('import sys\nsys.path.insert(0,"/work")\nimport solution\nprint("R269_IMPORTED",flush=True)\n'+task['hidden_tests']+'\nprint("R269_ACCEPTED")\n')
        execution=execute(p)
    result.update(execution_entered=True,execution_success='R269_IMPORTED' in execution['stdout'],
                  hidden_pass=execution['exit_code']==0 and 'R269_ACCEPTED' in execution['stdout'],execution=execution)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--model');p.add_argument('--preflight',action='store_true');p.add_argument('--run',action='store_true');a=p.parse_args()
    items=tasks();manifest=dict(version=VERSION,tasks=items,interfaces=INTERFACES,scope='24 new authored development calibration tasks; not independently reviewed; no Skill efficacy test',independent_review=False,protocol_sha256=sha(Path(__file__).read_bytes()),max_new_tokens=768)
    target=ROOT/'data/round269_protocol_calibration_v4.json'
    payload=json.dumps(manifest,indent=2).encode()
    if target.exists():assert target.read_bytes()==payload,'Frozen manifest differs; create a new version instead'
    else:target.write_bytes(payload)
    if not a.model:
        checks=[]
        for t in items:
            for interface in INTERFACES:
                gold=t['gold'] if interface=='strict' else 'Explanation\n```python\n'+t['gold']+'```\nDone'
                good=grade(t,gold,interface);bad=grade(t,'```python\n'+t['mutant']+'```',interface)
                assert good['hidden_pass'] and bad['execution_entered'] and not bad['hidden_pass'],(t['task'],interface,good,bad)
                checks.append(dict(task=t['task'],interface=interface,gold=good,mutant=bad))
        for raw in ['```python\nx=1\n```\n```python\nx=2\n```','```python\nx=1','```python\nimport os\n```','```python\nopen("x")\n```']:
            assert not grade(items[0],raw,'canonical')['format_valid']
        (ROOT/'outputs/round269_protocol_selfcheck.json').write_text(json.dumps(dict(checks=checks,model_generations=0,scope=manifest['scope']),indent=2))
        print(json.dumps(dict(tasks=len(items),interfaces=2,isolated_selfcheck_executions=len(checks)*2,model_generations=0)));return
    assert a.preflight != a.run,'Choose --preflight or --run'
    import torch
    from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
    path='/home/rui/models/'+a.model
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True);cfg=AutoConfig.from_pretrained(path,local_files_only=True)
    cap=min(8192,getattr(cfg,'text_config',cfg).max_position_embeddings);jobs=[]
    for i,t in enumerate(items):
        # Deterministic counterbalanced order; all prompts preflight before loading weights.
        for interface in (['strict','canonical'] if i%2==0 else ['canonical','strict']):
            user=INTERFACES[interface]+'\nTask: '+t['description']+'\nSignature: def '+t['signature']
            kwargs=dict(tokenize=False,add_generation_prompt=True)
            if a.model.startswith('Qwen3'):kwargs['enable_thinking']=False
            prompt=tok.apply_chat_template([dict(role='user',content=user)],**kwargs)
            n=len(tok(prompt,add_special_tokens=False).input_ids)
            assert user.strip() in prompt and n+768<=cap
            jobs.append(dict(task=t['task'],interface=interface,user=user,prompt=prompt,prompt_tokens=n,context_budget=cap))
    meta=dict(model=a.model,jobs=48,manifest_sha256=sha(payload),template_sha256=sha(tok.chat_template.encode()),dtype='bfloat16',quantized=False,model_generations=0)
    if a.preflight:
        (ROOT/f'outputs/round269_{a.model}_preflight.json').write_text(json.dumps(dict(**meta,prompts=jobs),indent=2))
        print(json.dumps(meta));return
    out=ROOT/f'outputs/round269_{a.model}_protocol_calibration.jsonl';assert not out.exists(),'Refuse overwrite'
    assert torch.cuda.is_available()
    model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    assert all(v.dtype==torch.bfloat16 for v in model.parameters() if v.is_floating_point())
    meta['model_generations_planned']=48
    out.with_suffix('.manifest.json').write_text(json.dumps(meta,indent=2))
    lookup={t['task']:t for t in items}
    with out.open('x') as f:
        for j in jobs:
            enc=tok(j['prompt'],add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():ids=model.generate(**{k:v.to('cuda:0') for k,v in enc.items()},do_sample=False,max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,j['prompt_tokens']:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True)
            row=dict(**j,model=a.model,manifest_sha256=sha(payload),output_ids=ids,raw_output=raw,budget_reached=len(ids)>=768,**grade(lookup[j['task']],raw,j['interface']))
            f.write(json.dumps(row)+'\n');f.flush();print(json.dumps({k:row[k] for k in ('task','interface','hidden_pass')}),flush=True)
            meta['model_generations']+=1
            out.with_suffix('.manifest.json').write_text(json.dumps(meta,indent=2))

from round269_tasks import tasks
if __name__=='__main__':main()


