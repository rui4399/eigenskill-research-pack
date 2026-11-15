"""Freeze expanded development inputs and explicit structure controls; CPU only."""
import hashlib,json,re
from pathlib import Path
from transformers import AutoTokenizer,AutoConfig
from round171_real_projects import ROOT
from round183_input_preflight import MODELS,SKILLS,sha
from round186_scenario_expansion import CASES

def neutral_structure(text):
    lines=[]
    for line in text.splitlines():
        if not line.strip(): lines.append('');continue
        heading=re.match(r'^(#{1,6})\s+',line)
        bullet=re.match(r'^\s*(?:[-*+] |\d+[.)] )',line)
        prefix=(heading.group(1)+' ') if heading else ('- ' if bullet else '')
        lines.append(prefix+'Follow the task requirements.')
    return '\n'.join(lines)

def freeze(path,payload):
    text=json.dumps(payload,ensure_ascii=False,indent=2)+'\n'
    if path.exists() and path.read_text()!=text:raise RuntimeError(f'frozen artifact differs: {path}')
    path.write_text(text)

def main():
    old_path=ROOT/'data/round182_development_manifest.json'
    old=json.loads(old_path.read_text());tasks=list(old['tasks'])
    for name,c in CASES.items():
        presentation=('Repair solution.py. Return the complete solution.py source, '
            'raw or in one Python fenced block, without explanation. '
            'Preserve signatures. The public assertions use a separately '
            'loaded solution module; do not copy their loader or tests into '
            'solution.py. No files, processes, or network access.\n\n'
            'Task:\n'+c['task']+'\n\nsolution.py:\n'+c['buggy']
            +'\nPublic assertions (not solution.py):\n'+c['tests'])
        tasks.append(dict(task=name,domain=c['domain'],cluster=c['cluster'],split='development',
            source_round=186,independent_review=False,relation_review='pending',
            presentation=presentation,presentation_sha256=sha(presentation)))
    assert len(tasks)==len({t['task'] for t in tasks})==22
    refs={s:(ROOT/'data/cross_family_skill_snapshots'/s/'SKILL.md').read_text() for s in SKILLS}
    conditions={'none':'','format-control':'Return only the complete Python source, raw or in one Python fenced block. Do not include explanation.'}
    conditions.update(refs)
    conditions.update({'structure-control:'+s:neutral_structure(ref) for s,ref in refs.items()})
    assert len(conditions)==10
    manifest=dict(scope='authored public development; no independent relation review',
        source_manifest_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),
        protocol='development-source-repair-v2; proposed controls v2; no scoring change',
        tasks=tasks,references=conditions,
        limitations=['structure controls preserve nonempty line count and heading/bullet category only',
            'not token-length matched; generic task-following semantics remain',
            'not all markdown structure retained; no isolation of a pure format effect',
            'old 18 presentations unchanged; legacy task wording retained'],
        implemented=dict(development=22,calibration=0,final=0),target=dict(development=96,calibration=64,final=256))
    freeze(ROOT/'data/round188_control_manifest_v2.json',manifest)
    rows=[]
    for model in MODELS:
        path=Path('/home/rui/models')/model
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        config=AutoConfig.from_pretrained(path,local_files_only=True)
        cap=min(8192,getattr(config,'text_config',config).max_position_embeddings)
        kwargs=dict(tokenize=False,add_generation_prompt=True)
        if model.startswith('Qwen3'):kwargs['enable_thinking']=False
        for task in tasks:
            for condition,ref in conditions.items():
                user='Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation']
                prompt=tok.apply_chat_template([dict(role='user',content=user)],**kwargs)
                n=len(tok(prompt,add_special_tokens=False).input_ids)
                assert user.strip() in prompt and task['presentation'].strip() in prompt
                assert n+768<=cap,(model,task['task'],condition,n,cap)
                rows.append(dict(model=model,task=task['task'],condition=condition,
                    prompt_tokens=n,reference_tokens=len(tok(ref,add_special_tokens=False).input_ids),
                    max_new_tokens=768,context_budget=cap,user_sha256=sha(user),prompt_sha256=sha(prompt),
                    template_sha256=sha(tok.chat_template),template_kwargs=kwargs,complete_input=True))
        print(json.dumps(dict(model=model,checked=220)),flush=True)
    assert len(rows)==1100
    summary={m:{c:dict(min_prompt=min(r['prompt_tokens'] for r in rows if r['model']==m and r['condition']==c),
        max_prompt=max(r['prompt_tokens'] for r in rows if r['model']==m and r['condition']==c),
        reference_tokens=next(r['reference_tokens'] for r in rows if r['model']==m and r['condition']==c))
        for c in conditions} for m in MODELS}
    result=dict(scope='tokenizer/config only; no weights or generations; not a behavioral result',
        records=1100,tasks=22,conditions=10,models=5,rows=rows,summary=summary,
        manifest_sha256=hashlib.sha256((ROOT/'data/round188_control_manifest_v2.json').read_bytes()).hexdigest())
    freeze(ROOT/'outputs/round188_control_preflight.json',result)
    print(json.dumps(dict(records=1100,max_prompt=max(r['prompt_tokens'] for r in rows))))

if __name__=='__main__':main()
