import json, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
m='/home/rui/models/Qwen3.5-0.8B'; t=AutoTokenizer.from_pretrained(m,local_files_only=True); model=AutoModelForCausalLM.from_pretrained(m,dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
task=json.load(open('experiments/eigenskill_real_skills/outputs/round113_protocol_24_tasks.json'))[0]
ref='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'; opts='\n'.join(f"{k}. {v}" for k,v in task['options'].items())
base=f"Use this reference as guidance:\n{ref}\n\nTask: {task['rewrite']}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: List the observed facts and evidence. Choose the option that best describes the first evidence action.\n"
for s in ['Answer:','The correct option is','Final answer:','Choice:','Option:']:
 ids=t(base+s,add_special_tokens=False)['input_ids']; d={}
 for k in 'ABCD':
  z=ids+t(' '+k,add_special_tokens=False)['input_ids']; x=torch.tensor([z],device='cuda')
  with torch.inference_mode(): l=model(input_ids=x,use_cache=False).logits.float()
  d[k]=float(torch.log_softmax(l,dim=-1)[0,len(ids)-1,z[-1]])
 print(s,d)
