"""Real model text-action calibration on R168 emulated tools; no Skill comparison."""
import argparse
import hashlib
import json
import time
from pathlib import Path
import torch
import transformers
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
from round168_tool_episodes import Episode, TASKS

PROTOCOL = 'Operate the local fixture. Each assistant reply must be ONE raw JSON object, no Markdown, no explanation, no code fences.\nAction envelope: {"tool": TOOL_NAME, "args": OBJECT}. Replace TOOL_NAME with one tool name; never output a list of tools.\nValid tools and argument contracts:\ninspect: args must be exactly {}. Example: {"tool":"inspect","args":{}}\nsubmit: args is the artifact object requested by the task, directly, without an artifact wrapper. General envelope example for an unrelated artifact: {"tool":"submit","args":{"example_field":"example_value"}}. Use the actual task fields, not this example field.\ncheck: args must be exactly {}. Available for debug, property and mcp. Checks the latest submitted artifact.\nrun: verification only. args must contain only suite, whose value is unit or integration. Example: {"tool":"run","args":{"suite":"unit"}}\nfinish: args must be exactly {}. Example: {"tool":"finish","args":{}}\nTool results are real fixture responses. Use returned event IDs as evidence only when the task requires them. Never invent results. After an error, correct the action instead of repeating it. Submit the artifact before checking it; finish only when the task is complete.\nMaximum 8 actions, 256 generated tokens per action. No shell or network.\n'

def parse_action(text):
    a=json.loads(text)
    if type(a) is not dict or set(a)!={'tool','args'} or type(a['tool']) is not str or type(a['args']) is not dict:
        raise ValueError('invalid_action_contract')
    return a

def main():
    p=argparse.ArgumentParser(); p.add_argument('--model',required=True); p.add_argument('--out',required=True)
    a=p.parse_args(); out=Path(a.out)
    if out.exists(): raise FileExistsError(out)
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    cfg=AutoConfig.from_pretrained(a.model,local_files_only=True)
    capacity=min(getattr(getattr(cfg,'text_config',cfg),'max_position_embeddings'),8192)
    torch.manual_seed(170)
    # Preflight every initial input before loading GPU; recheck entire history every turn.
    for task in TASKS.values():
        ids=tok.apply_chat_template([{'role':'user','content':PROTOCOL+task}],add_generation_prompt=True,enable_thinking=False)
        if len(ids)+256>capacity: raise ValueError('initial_context_overflow')
    model=AutoModelForCausalLM.from_pretrained(a.model,local_files_only=True,dtype=torch.bfloat16,
        device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    torch.cuda.reset_peak_memory_stats()
    with out.open('x',encoding='utf-8') as f:
        for domain,task in TASKS.items():
            ep=Episode(domain); messages=[{'role':'user','content':PROTOCOL+task}]
            turns=[]; stop='action_budget'; start=time.monotonic()
            for step in range(8):
                prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,enable_thinking=False)
                encoded=tok(prompt,add_special_tokens=False,return_tensors='pt'); n=encoded.input_ids.shape[1]
                if n+256>capacity:
                    stop='context_overflow'; break
                with torch.inference_mode():
                    ids=model.generate(**{k:v.to('cuda:0') for k,v in encoded.items()},do_sample=False,
                        max_new_tokens=256,pad_token_id=tok.eos_token_id)[0,n:].tolist()
                output=tok.decode(ids,skip_special_tokens=True)
                eos=model.generation_config.eos_token_id
                ended=bool(ids and ids[-1] in (eos if isinstance(eos,list) else [eos]))
                turn=dict(step=step,prompt=prompt,prompt_tokens=n,context_budget=capacity,
                          output=output,output_ids=ids,exhausted=len(ids)>=256 and not ended)
                messages.append({'role':'assistant','content':output})
                try:
                    action=parse_action(output); turn['action']=action
                    if action['tool']=='finish' and action['args']=={}:
                        turn['response']={'finished':True}; turns.append(turn); stop='finish'; break
                    response=ep.call(action['tool'],action['args'])
                except (ValueError,TypeError) as exc:
                    response={'error':'invalid_action','detail':str(exc)}
                turn['response']=response; turns.append(turn)
                messages.append({'role':'user','content':'Tool response: '+json.dumps(response)+ '\nReturn the next JSON action only.'})
            row=dict(domain=domain,condition='none',turns=turns,events=ep.events,artifact=ep.artifact,
                     grade=ep.grade(),stop=stop,seconds=time.monotonic()-start)
            f.write(json.dumps(row)+'\n'); f.flush()
            print(json.dumps(dict(domain=domain,grade=row['grade'],stop=stop,turns=len(turns))),flush=True)
    digest=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
    meta=dict(model=a.model,dtype='bfloat16',quantized=False,condition='none',episodes=4,
              scope='R170 explicit interface instructions; same R168 fixtures; no Skill efficacy estimate',
              runner_sha256=digest(__file__),fixture_sha256=digest(Path(__file__).with_name('round168_tool_episodes.py')),
              template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),
              torch=torch.__version__,transformers=transformers.__version__,seed=170,
              peak_allocated_bytes=torch.cuda.max_memory_allocated(),max_actions=8,max_new_tokens_per_action=256)
    out.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2))

if __name__=='__main__': main()
