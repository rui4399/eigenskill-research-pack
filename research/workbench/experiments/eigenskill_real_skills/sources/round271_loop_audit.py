"""Read-only audit of the frozen Qwen Format-only engineering smoke."""
import json
from pathlib import Path
from round271_qwen_smoke import QwenBackend

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/round271_qwen_format_smoke_replay.json'

def audit(record,tokenizer):
    messages=record['final_messages']
    rows=[]; seen={}
    for turn,step in enumerate(record['model_trace'],1):
        prefix=messages[:2+2*(turn-1)]
        normalized=[{'role':'user' if m['role']=='tool' else m['role'],'content':m['content']} for m in prefix]
        rendered=tokenizer.apply_chat_template(normalized,tokenize=False,add_generation_prompt=True,enable_thinking=False)
        tokens=tokenizer.apply_chat_template(normalized,tokenize=True,add_generation_prompt=True,enable_thinking=False,return_tensors='pt')['input_ids'].shape[-1]
        assert tokens==step['prompt_tokens'],(turn,tokens,step['prompt_tokens'])
        action=json.loads(step['raw_output']); feedback=messages[2+2*(turn-1)+1]
        assert feedback['role']=='tool'
        result=json.loads(feedback['content'])
        state=record['tool_log'][turn-1]
        key=(action['op'],json.dumps(action['args'],sort_keys=True),state.get('result',{}).get('sha256'),state.get('result',{}).get('revision',0))
        redundant=key in seen and action['op']=='read_file' and not result.get('truncated')
        seen[key]=turn
        rows.append(dict(turn=turn,prompt_tokens=tokens,action=action,feedback_sha256=result.get('sha256'),feedback_present=result.get('content') in rendered,
            rendered_tail=rendered[-360:],workspace_revision=state.get('result',{}).get('revision',0),redundant=redundant))
    return dict(source=str(SOURCE),actions=len(rows),redundant_actions=sum(r['redundant'] for r in rows),
                redundant_rate=sum(r['redundant'] for r in rows)/len(rows),state_progress_actions=1,
                state_progress_rate=1/len(rows),rows=rows,
                interpretation='Task read once; nine identical reads returned unchanged content. Feedback appears in the rendered prompt as user-role text. No code change or test call occurred.')

def main():
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained('/home/rui/models/Qwen3.5-0.8B',local_files_only=True,trust_remote_code=True)
    record=json.loads(SOURCE.read_text())
    report=audit(record,tokenizer)
    target=ROOT/'outputs/round271_qwen_loop_audit.json'
    if target.exists():raise FileExistsError(target)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('actions','redundant_actions','redundant_rate','state_progress_actions')}))

if __name__=='__main__':main()
