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

PROTOCOL = '''Operate the provided local fixture using one action per reply.
Return only JSON {"tool":"inspect|submit|check|run|finish","args":{...}}.
inspect/check/finish take {}. submit takes the requested artifact directly as args.
run is available only for verification and takes {"suite":"unit"} or {"suite":"integration"}.
You will receive the action result and event ID. Inspect when useful, submit your artifact,
execute checks, and call finish when done. Do not invent event IDs or tool results.
Maximum 8 actions. Each reply has a 256-token generation budget. No shell or network.
'''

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
    torch.manual_seed(169)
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
              scope='development tool protocol calibration on in-process emulation; no efficacy estimate',
              runner_sha256=digest(__file__),fixture_sha256=digest(Path(__file__).with_name('round168_tool_episodes.py')),
              template_sha256=hashlib.sha256(tok.chat_template.encode()).hexdigest(),
              torch=torch.__version__,transformers=transformers.__version__,seed=169,
              peak_allocated_bytes=torch.cuda.max_memory_allocated(),max_actions=8,max_new_tokens_per_action=256)
    out.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2))

if __name__=='__main__': main()
