"""Reconstruct R63/R64 scoring inputs without loading model weights."""
import sys,json,collections
from pathlib import Path
from transformers import AutoTokenizer
ROOT=Path(__file__).resolve().parents[1]; HOST=ROOT.parents[1]
sys.path.insert(0,str(HOST))
from run_round63_structure_control import read_ref,fit_length,structure_neutral_control,make_prompt
tasks=json.loads((ROOT/'outputs/round48_independent_holdout_four_positions.json').read_text(encoding='utf-8')) if (ROOT/'outputs/round48_independent_holdout_four_positions.json').exists() else None
if tasks is None:
    candidates=list(ROOT.glob('**/*round48*json'))
    print('missing tasks; candidates',candidates);raise SystemExit(2)
models={'Qwen3-0.6B':'/home/rui/models/Qwen3-0.6B','Qwen2.5-1.5B-Instruct':'/home/rui/models/Qwen2.5-1.5B-Instruct','Qwen3.5-0.8B':'/home/rui/models/Qwen3.5-0.8B'}
full=Path('/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md')
wrong=Path('/mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/verification-before-completion/SKILL.md')
out=[]
for model,path in models.items():
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    refs={'format-control':'(No Skill content. Use the same question and choose the best answer.)','full':read_ref(str(full),tok),'wrong':read_ref(str(wrong),tok)}
    length=len(tok(refs['full'],add_special_tokens=False).input_ids)
    refs['length-control']=fit_length('Neutral reference text. It contains no debugging rule, recommendation, or task-specific procedure.',tok,length)
    refs['structure-control']=structure_neutral_control(refs['full'],tok,length)
    refs['rules-only']='Core procedure: before proposing a fix, read the complete error and gather evidence. Reproduce the problem consistently when possible. Check recent changes and trace the failing data flow. State one hypothesis, test it with the smallest change, and verify the result before continuing. Do not guess or apply symptom fixes before identifying a root cause.'
    for task in tasks:
        for condition,ref in refs.items():
            prompt=make_prompt(task,ref)
            ids=tok(prompt,add_special_tokens=False).input_ids
            kept=tok(prompt,add_special_tokens=False,truncation=True,max_length=511).input_ids
            decoded=tok.decode(kept,skip_special_tokens=True)
            answer_ids=[tok(' '+v,add_special_tokens=False).input_ids for v in task['options'].values()]
            out.append({'model':model,'task_id':task['id'],'pair_id':task.get('pair_id'),'condition':condition,'full_prompt_tokens':len(ids),'kept_prompt_tokens':len(kept),'truncated':len(ids)>len(kept),'task_text_retained':task['rewrite'] in decoded,'all_options_retained':all(v in decoded for v in task['options'].values()),'answer_instruction_retained':'Return exactly one uppercase option letter.' in decoded,'min_answer_tokens':min(map(len,answer_ids)),'max_answer_tokens':max(map(len,answer_ids)),'scored_answer_tokens_min':min(min(len(x),max(1,512-len(kept))) for x in answer_ids),'scored_answer_tokens_max':max(min(len(x),max(1,512-len(kept))) for x in answer_ids),'decoded_suffix':decoded[-100:]})
    print('audited',model,flush=True)
result={'source_script':'run_round63_structure_control.py','max_length':512,'records':out}
summary={}
for model in models:
    summary[model]={}
    for condition in refs:
        rs=[r for r in out if r['model']==model and r['condition']==condition]
        summary[model][condition]={k:sum(bool(r[k]) for r in rs) for k in ['truncated','task_text_retained','all_options_retained','answer_instruction_retained']}
        summary[model][condition]['n']=len(rs)
        summary[model][condition]['mean_full_prompt_tokens']=round(sum(r['full_prompt_tokens'] for r in rs)/len(rs),1)
        summary[model][condition]['mean_scored_answer_tokens']=round(sum(r['scored_answer_tokens_min'] for r in rs)/len(rs),1)
result['summary']=summary
(ROOT/'outputs/round158_truncation_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
