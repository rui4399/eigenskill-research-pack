import json
from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
ROOT=Path(__file__).resolve().parents[1]
tok=AutoTokenizer.from_pretrained('/home/rui/models/Qwen3.5-0.8B',local_files_only=True)
m=AutoModelForCausalLM.from_pretrained('/home/rui/models/Qwen3.5-0.8B',local_files_only=True,dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval()
captured={}
def save(_m,_i,o):
    z=o[0] if isinstance(o,tuple) else o
    captured['state']=z.detach().clone()
handle=m.model.layers[22].register_forward_hook(save)
x=tok('Question: Which action gathers evidence first?\nA. Inspect logs.\nB. Guess.\nC. Delete logs.\nD. Ignore.\nAnswer:',return_tensors='pt',add_special_tokens=False).to('cuda:0')
with torch.inference_mode(): base=m(**x,output_hidden_states=True,use_cache=False)
handle.remove()
state=captured['state']; diffs=[float((h-state).abs().max()) for h in base.hidden_states if h.shape==state.shape]
def replace(_m,_i,o):
    z=o[0] if isinstance(o,tuple) else o
    z=z.clone(); z[:,-1]=state[:,-1]
    return (z,*o[1:]) if isinstance(o,tuple) else z
handle=m.model.layers[22].register_forward_hook(replace)
with torch.inference_mode(): patched=m(**x,use_cache=False)
handle.remove()
r={'model':'Qwen3.5-0.8B','dtype':str(next(m.parameters()).dtype),'layer_index_zero_based':22,'hidden_states_count':len(base.hidden_states),'max_abs_hook_vs_hidden_states23':float((state-base.hidden_states[23]).abs().max()),'max_abs_noop_last_logits':float((base.logits[:,-1].float()-patched.logits[:,-1].float()).abs().max()),'candidate_token_ids':{k:tok(' '+k,add_special_tokens=False).input_ids for k in 'ABCD'},'prompt_tokens':x.input_ids.shape[1],'peak_allocated_mib':torch.cuda.max_memory_allocated()/2**20}
(ROOT/'outputs/round152_live_hook_check.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
print(json.dumps(r,indent=2))
