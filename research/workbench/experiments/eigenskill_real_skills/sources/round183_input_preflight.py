"""Tokenizer-only, complete-input gate for five local models. No inference."""
import hashlib
import json
from pathlib import Path
from transformers import AutoTokenizer, AutoConfig
from round171_real_projects import ROOT

MODELS=['Qwen3-0.6B','Qwen2.5-1.5B-Instruct','Qwen3.5-0.8B',
        'OLMo-2-0425-1B-Instruct','SmolLM2-1.7B-Instruct']
SKILLS=['systematic-debugging','verification-before-completion',
        'property-based-testing','mcp-builder']

def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()

def main():
    manifest_path=ROOT/'data/round182_development_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    refs={s:(ROOT/'data/cross_family_skill_snapshots'/s/'SKILL.md').read_text() for s in SKILLS}
    rows=[]; templates={}
    for model in MODELS:
        path=Path('/home/rui/models')/model
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        config=AutoConfig.from_pretrained(path,local_files_only=True)
        text_config=getattr(config,'text_config',config)
        cap=min(8192,text_config.max_position_embeddings)
        templates[model]=sha(tok.chat_template)
        for task in manifest['tasks']:
            for condition,ref in [('none','')]+list(refs.items()):
                user=('Reference (optional supporting material):\n'+ref+'\n\n'+task['presentation'])
                kwargs=dict(tokenize=False,add_generation_prompt=True)
                if model.startswith('Qwen3'):
                    kwargs['enable_thinking']=False
                prompt=tok.apply_chat_template([dict(role='user',content=user)],**kwargs)
                ids=tok(prompt,add_special_tokens=False).input_ids
                # Official templates may trim the outer message whitespace.
                # Check the entire stripped message, not merely a task substring.
                assert user.strip() in prompt
                assert task['presentation'].strip() in prompt
                assert not ref or ref.strip() in prompt
                assert len(ids)+768<=cap,(model,task['task'],condition,len(ids),cap)
                rows.append(dict(model=model,task=task['task'],condition=condition,
                    prompt_tokens=len(ids),max_new_tokens=768,context_budget=cap,
                    prompt_sha256=sha(prompt),user_sha256=sha(user),
                    reference_sha256=sha(ref),task_presentation_sha256=sha(task['presentation']),
                    template_kwargs=kwargs,complete_input=True))
        print(json.dumps(dict(model=model,checked=90)),flush=True)
    assert len(rows)==450
    report=dict(scope='tokenizer-only preflight; no weights loaded or model generations',
                manifest_sha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                templates=templates,rows=rows,
                summary={m:dict(records=len([r for r in rows if r['model']==m]),
                    min_prompt=min(r['prompt_tokens'] for r in rows if r['model']==m),
                    max_prompt=max(r['prompt_tokens'] for r in rows if r['model']==m)) for m in MODELS})
    (ROOT/'outputs/round183_input_preflight.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['summary']))

if __name__=='__main__':main()
