import json, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
model_path='/home/rui/models/Qwen3-0.6B'
tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
model=AutoModelForCausalLM.from_pretrained(model_path,dtype=torch.bfloat16,device_map={'':'cuda:0'},local_files_only=True,attn_implementation='sdpa').eval()
task=json.loads(open('experiments/eigenskill_real_skills/outputs/round81_unseen_relevant_four_positions.json').read())[0]
ref='(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)'
opts='\n'.join(f"{k}. {v}" for k,v in task['options'].items())
base=f"Use this reference as guidance:\n{ref}\n\nTask: {task['rewrite']}\nOptions:\n{opts}\n\nPrevious stage choices:\n(none)\n\nStage 1: List the observed facts and evidence. Choose the option that best describes the first evidence action.\n"
for suffix in ['Return exactly one uppercase option letter.','Answer:','The correct option is','Final answer:']:
    ids=tok(base+suffix,add_special_tokens=False)['input_ids']; scores={}
    for k in 'ABCD':
        z=ids+tok(' '+k,add_special_tokens=False)['input_ids']; x=torch.tensor([z],device='cuda')
        with torch.inference_mode(): logits=model(input_ids=x,use_cache=False).logits.float()
        scores[k]=float(torch.log_softmax(logits,dim=-1)[0,len(ids)-1,z[-1]])
    print(suffix,scores)
