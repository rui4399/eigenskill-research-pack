from __future__ import annotations

import argparse, json
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

RULES = (
    "Core procedure: before proposing a fix, read the complete error and gather evidence. "
    "Reproduce the problem consistently when possible. Check recent changes and trace the failing data flow. "
    "State one hypothesis, test it with the smallest change, and verify the result before continuing. "
    "Do not guess or apply symptom fixes before identifying a root cause."
)
FORMAT = "(No Skill content. Use the same question and choose the best answer.)"

def prompt(task: dict[str, Any], ref: str) -> tuple[str, int, int]:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    text = ("Choose exactly one best option.\n\nReference guidance:\n" + ref +
            "\n\nQuestion: " + task["rewrite"] + "\n\nOptions:\n" + options +
            "\n\nReturn exactly one uppercase option letter.")
    q0 = text.index(task["rewrite"])
    return text, q0, q0 + len(task["rewrite"])

def question_end(tok: Any, text: str, q0: int, q1: int) -> int:
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    pos = [i for i, (s, e) in enumerate(enc["offset_mapping"]) if e > s and s >= q0 and e <= q1]
    if not pos: raise RuntimeError("question token not found")
    return pos[-1]

def capture(model: Any, tok: Any, text: str, q0: int, q1: int, layer: int, device: str) -> torch.Tensor:
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True, return_tensors="pt")
    offsets = enc.pop("offset_mapping")[0].tolist()
    pos = [i for i, (s, e) in enumerate(offsets) if e > s and s >= q0 and e <= q1][-1]
    batch = {k: v.to(device) for k, v in enc.items()}
    with torch.inference_mode(): out = model(**batch, output_hidden_states=True, use_cache=False)
    return out.hidden_states[layer][0, pos].float().detach()

def score(model: Any, tok: Any, prefix: str, choices: dict[str, str], module: Any,
          patch_pos: int, replacement: torch.Tensor | None, device: str, max_length: int) -> dict[str, float]:
    pref = tok(prefix, add_special_tokens=False, truncation=True, max_length=max_length - 1)["input_ids"]
    examples = [(k, tok(" " + v, add_special_tokens=False)["input_ids"]) for k, v in choices.items()]
    batches = [pref + ids[:max(1, max_length-len(pref))] for _, ids in examples]
    width = max(map(len, batches)); pad = tok.pad_token_id
    idsb = torch.full((len(batches), width), pad, dtype=torch.long, device=device)
    mask = torch.zeros_like(idsb); lengths=[]
    for i, ids in enumerate(batches):
        idsb[i,:len(ids)] = torch.tensor(ids, dtype=torch.long, device=device); mask[i,:len(ids)] = 1
        lengths.append(len(ids)-len(pref))
    def hook(_m: Any, _in: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        hidden = hidden.clone()
        if replacement is not None: hidden[:, min(patch_pos, hidden.shape[1]-1), :] = replacement.to(hidden.device, hidden.dtype)
        return (hidden, *output[1:]) if isinstance(output, tuple) else hidden
    h = module.register_forward_hook(hook)
    try:
        with torch.inference_mode(): logits = model(input_ids=idsb, attention_mask=mask, use_cache=False).logits.float()
        lp = torch.log_softmax(logits, dim=-1)
    finally: h.remove()
    out={}
    for i,(label,_) in enumerate(examples):
        n=lengths[i]; pred=lp[i,len(pref)-1:len(pref)-1+n]; target=idsb[i,len(pref):len(pref)+n]
        out[label]=float(pred.gather(1,target[:,None]).squeeze(1).mean().item())
    return out

def decide(scores: dict[str,float], gold: str) -> tuple[str,bool,float]:
    order=sorted(scores.items(), key=lambda x:x[1], reverse=True)
    return order[0][0], order[0][0]==gold, order[0][1]-order[1][1]

def main() -> None:
    ap=argparse.ArgumentParser(); ap.add_argument("--model",required=True); ap.add_argument("--tasks",required=True)
    ap.add_argument("--out",required=True); ap.add_argument("--layer",type=int,default=11); ap.add_argument("--max-length",type=int,default=512)
    a=ap.parse_args(); device="cuda:0"
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(a.model,dtype=torch.bfloat16,device_map={"":device},local_files_only=True,attn_implementation="sdpa").eval()
    tasks=json.loads(Path(a.tasks).read_text(encoding="utf-8")); rows=[]
    for task in tasks:
        rp=prompt(task,RULES); fp=prompt(task,FORMAT); pos=question_end(tok,fp[0],fp[1],fp[2])
        src=capture(model,tok,*rp,a.layer,device); tgt=capture(model,tok,*fp,a.layer,device); delta=src-tgt
        rand=torch.randn_like(delta); rand=rand/rand.norm()*max(float(delta.norm()),1e-8)
        reps={"baseline_format":None,"rules_source":src,"random_equal_norm":tgt+rand}
        for name,repl in reps.items():
            scores=score(model,tok,fp[0],task["options"],model.model.layers[a.layer-1],pos,repl,device,a.max_length)
            pred,correct,margin=decide(scores,task["gold"])
            rows.append({"task_id":task["id"],"pair_id":task.get("pair_id"),"position_variant":task.get("position_variant"),"layer":a.layer,"intervention":name,"prediction":pred,"correct":correct,"margin":margin,"scores":scores,"delta_norm":float(delta.norm())})
        del src,tgt,delta,rand; torch.cuda.empty_cache()
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True); out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({"model":a.model,"tasks":len(tasks),"rows":len(rows),"layer":a.layer,"dtype":"torch.bfloat16","quantized":False,"source":"rules-only","target":"format-control","patch_position":"question_end","interventions":list(reps)},ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"tasks":len(tasks),"rows":len(rows),"layer":a.layer},ensure_ascii=False))

if __name__ == "__main__": main()
