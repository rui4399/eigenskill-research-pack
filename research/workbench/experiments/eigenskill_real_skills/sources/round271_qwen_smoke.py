"""Format-only engineering smoke on a known development fixture, never R271 efficacy data."""
import json
from pathlib import Path
from round271_model_loop import run_instance
from round271_workflow_engine import Workflow,digest

ROOT=Path(__file__).resolve().parents[1]
MODEL='/home/rui/models/Qwen3.5-0.8B'

class QwenBackend:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        self.torch=torch
        self.tokenizer=AutoTokenizer.from_pretrained(MODEL,local_files_only=True,trust_remote_code=True)
        self.model=AutoModelForCausalLM.from_pretrained(MODEL,local_files_only=True,trust_remote_code=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
    def _encode(self,messages):
        return self.tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False,return_tensors='pt')
    def count(self,messages):return self._encode(messages)['input_ids'].shape[-1]
    def generate(self,messages,allowance):
        encoded=self._encode(messages).to('cuda:0')
        with self.torch.inference_mode():
            output=self.model.generate(**encoded,do_sample=False,max_new_tokens=allowance,pad_token_id=self.tokenizer.eos_token_id)
        generated=output[0,encoded['input_ids'].shape[-1]:].tolist()
        return self.tokenizer.decode(generated,skip_special_tokens=True).strip(),len(generated)

def main():
    import tempfile
    backend=QwenBackend()
    with tempfile.TemporaryDirectory(prefix='r271-qwen-smoke-') as folder:
        root=Path(folder);fixture=root/'fixture';fixture.mkdir()
        (fixture/'TASK.md').write_text('Fix value(x): expected x+1. Run the public test before and after any change.')
        (fixture/'solution.py').write_text('def value(x):\n    return x-1\n')
        test='import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n'
        (fixture/'public_tests.py').write_text(test)
        hidden=root/'hidden.py';hidden.write_text(test+'assert solution.value(0)==1\n')
        wf=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'])
        try:
            instruction=('Return exactly one JSON object per response: {"op":"read_file","args":{"path":"TASK.md"}}, '
              '{"op":"run_public_tests","args":{}}, {"op":"write_file","args":{"path":"solution.py","content":"..."}}, '
              'or {"op":"submit","args":{}}. Do not use Markdown. You may call one tool each turn. '
              'Tool results arrive as the next user message. Diagnose and fix the task, then submit.')
            result=run_instance(wf,backend,[dict(role='system',content=instruction),dict(role='user',content='Work on TASK.md in the isolated project.')],32768)
            replay=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'])
            try:
                for name in replay.writable:
                    if result['final_snapshot'][name] is not None:
                        replay.call('write_file',path=name,content=result['final_snapshot'][name])
                repeated=replay.call('submit')
                result['score_replay_match']=all(repeated[k]==result['score'][k] for k in ('hidden_pass','hidden_function_pass','exit_code','final_sha256'))
                assert result['score_replay_match']
            finally:replay.close()
            result['model']='Qwen3.5-0.8B';result['precision']='BF16';result['condition']='Format';result['purpose']='engineering smoke only'
            result['model_path']=MODEL;result['initial_sha256']={p:digest((fixture/p).read_bytes()) for p in ('TASK.md','solution.py','public_tests.py')}
            output=ROOT/'outputs/round271_qwen_format_smoke_tool_role.json'
            if output.exists():raise FileExistsError(output)
            output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps({k:result[k] for k in ('termination','decisions','generated_tokens','vwc')}))
        finally:wf.close()

if __name__=='__main__':main()
