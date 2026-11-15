"""R270 exploratory Skill utility on frozen R269 development tasks; no independent-test claim."""
import argparse,hashlib,json,random,re
from pathlib import Path
from round269_protocol_calibration import ROOT,grade,BASE
from round269_tasks import tasks

MODEL='Qwen3.5-0.8B'
VERSION='r270-dev-skill-utility-v1'
SKILLS=['systematic-debugging','verification-before-completion','test-driven-development','mcp-builder']
DOMAIN_SKILL=dict(debugging=SKILLS[0],verification=SKILLS[1],property=SKILLS[2],mcp=SKILLS[3])
CONDITIONS=['none','format','relevant','irrelevant','structure']

def sha(data):return hashlib.sha256(data).hexdigest()
def skill_texts():
    root=Path('/mnt/c/Users/18042/.codex/skills')
    if not root.exists():root=Path('/mnt/c/Users/18042/.codex/skills')
    return {s:(root/s/'SKILL.md').read_text(encoding='utf-8') for s in SKILLS}

def structure(text):
    # Preserve visible section scaffold and approximate character footprint.
    lines=[]
    neutral='Documentation layout note. Follow the task specification and the stated output format. '
    for line in text.splitlines():
        if line.startswith('#'):
            lines.append(line)
        elif not line.strip():lines.append('')
        else:
            n=max(1,round(len(line)/len(neutral)))
            lines.append((neutral*n)[:max(len(line),len(neutral))])
    return '\n'.join(lines)+'\n'

def build():
    texts=skill_texts();items=tasks();assert len(items)==24
    frozen=ROOT/'data/round269_protocol_calibration_v4.json'
    assert frozen.exists()
    jobs=[]
    for i,t in enumerate(items):
        primary=DOMAIN_SKILL[t['domain']]
        wrong=DOMAIN_SKILL[['verification','property','mcp','debugging'][['debugging','verification','property','mcp'].index(t['domain'])]]
        rationale={
            'debugging':'Provisional: systematic diagnosis may help implement edge-case-sensitive functions; direct applicability to a short function is unverified.',
            'verification':'Provisional: evidence checking may help implement acceptance predicates; the Skill concerns completion claims and may be only indirectly relevant.',
            'property':'Provisional: test-driven development may encourage checking invariants; direct relevance to one-shot code synthesis is unverified.',
            'mcp':'Provisional: MCP protocol design may help handling typed blocks, capabilities and replies; many tasks are narrower than server design.'}[t['domain']]
        for condition in CONDITIONS:
            chosen=wrong if condition=='irrelevant' else primary if condition in ('relevant','structure') else None
            if condition=='none':prefix='Implement the complete solution.py preserving the specified function signature. Do not access files, processes or network.'
            else:prefix=BASE+'Return raw Python source OR exactly one complete Python fenced block. Optional explanation outside that block is permitted. Multiple or incomplete blocks are rejected.'
            if chosen:
                content=structure(texts[chosen]) if condition=='structure' else texts[chosen]
                prefix+='\nReference document (use only applicable guidance; task specification wins):\n'+content
            user=prefix+'\nTask: '+t['description']+'\nSignature: def '+t['signature']
            jobs.append(dict(task=t['task'],domain=t['domain'],difficulty=t['difficulty'],condition=condition,primary_skill=primary,loaded_skill=chosen,relation='proposed-relevant' if condition=='relevant' else 'proposed-irrelevant-unreviewed' if condition=='irrelevant' else None,relation_rationale=rationale if condition in ('relevant','irrelevant') else None,user=user,user_sha256=sha(user.encode())))
    assert len(jobs)==120 and len({(j['task'],j['condition']) for j in jobs})==120
    return dict(version=VERSION,model=MODEL,precision='bfloat16',decode='greedy',max_new_tokens=768,r269_manifest_sha256=sha(frozen.read_bytes()),protocol_sha256=sha(Path(__file__).read_bytes()),tasks_sha256=sha((ROOT/'sources/round269_tasks.py').read_bytes()),skills={s:dict(sha256=sha(texts[s].encode()),bytes=len(texts[s].encode())) for s in SKILLS},conditions=CONDITIONS,relation_review_status='all provisional; no independent human semantic review',jobs=jobs)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preflight',action='store_true');ap.add_argument('--run',action='store_true');a=ap.parse_args()
    manifest=build();path=ROOT/'data/round270_skill_utility_manifest.json';payload=json.dumps(manifest,indent=2,ensure_ascii=False).encode()
    if path.exists():assert path.read_bytes()==payload,'Frozen manifest differs'
    else:path.write_bytes(payload)
    if not (a.preflight or a.run):
        print(json.dumps(dict(jobs=120,skills=manifest['skills'],r269_manifest_sha256=manifest['r269_manifest_sha256'])));return
    import torch
    from transformers import AutoTokenizer,AutoConfig,AutoModelForCausalLM
    model_path='/home/rui/models/Qwen3.5-0.8B'
    tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True,trust_remote_code=True)
    cfg=AutoConfig.from_pretrained(model_path,local_files_only=True,trust_remote_code=True)
    cap=min(8192,getattr(cfg,'text_config',cfg).max_position_embeddings)
    jobs=[]
    for j in manifest['jobs']:
        kwargs=dict(tokenize=False,add_generation_prompt=True,enable_thinking=False)
        prompt=tok.apply_chat_template([dict(role='user',content=j['user'])],**kwargs)
        n=len(tok(prompt,add_special_tokens=False)['input_ids'])
        assert n+768<=cap,(j['task'],j['condition'],n,cap)
        jobs.append(dict(**j,prompt=prompt,prompt_tokens=n,context_budget=cap))
    meta=dict(model=MODEL,jobs=120,manifest_sha256=sha(payload),template_sha256=sha(tok.chat_template.encode()),dtype='bfloat16',quantized=False,model_generations=0,prompt_tokens_min=min(x['prompt_tokens'] for x in jobs),prompt_tokens_max=max(x['prompt_tokens'] for x in jobs))
    if a.preflight:
        (ROOT/'outputs/round270_preflight.json').write_text(json.dumps(dict(**meta,job_details=jobs),indent=2,ensure_ascii=False))
        print(json.dumps(meta));return
    out=ROOT/'outputs/round270_Qwen3.5-0.8B_skill_utility.jsonl';assert not out.exists(),'Refuse overwrite'
    assert torch.cuda.is_available()
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    assert all(x.dtype==torch.bfloat16 for x in model.parameters() if x.is_floating_point())
    meta['model_generations_planned']=120
    sidecar=out.with_suffix('.manifest.json');sidecar.write_text(json.dumps(meta,indent=2))
    lookup={t['task']:t for t in tasks()}
    order=list(range(120));random.Random(270).shuffle(order)
    with out.open('x') as f:
        for ix in order:
            j=jobs[ix];enc=tok(j['prompt'],add_special_tokens=False,return_tensors='pt')
            with torch.inference_mode():ids=model.generate(**{k:v.to('cuda:0') for k,v in enc.items()},do_sample=False,max_new_tokens=768,pad_token_id=tok.eos_token_id)[0,j['prompt_tokens']:].tolist()
            raw=tok.decode(ids,skip_special_tokens=True)
            score=grade(lookup[j['task']],raw,'canonical')
            row=dict(**j,model=MODEL,manifest_sha256=sha(payload),output_ids=ids,raw_output=raw,budget_reached=len(ids)>=768,**score)
            f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
            meta['model_generations']+=1;sidecar.write_text(json.dumps(meta,indent=2))
            print(json.dumps(dict(done=meta['model_generations'],task=j['task'],condition=j['condition'],hidden_pass=row['hidden_pass'])),flush=True)
if __name__=='__main__':main()
