"""Load an unmodified local checkpoint on CUDA and generate one free response."""
import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load(model_path):
    assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(model_path, dtype=torch.bfloat16,
        device_map={"": "cuda:0"}, local_files_only=True, attn_implementation="sdpa").eval()
    assert not getattr(model.config, "quantization_config", None)
    assert not getattr(model, "is_quantized", False)
    assert all(p.device.type == "cuda" and p.dtype == torch.bfloat16 for p in model.parameters())
    return tokenizer, model


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tok, model = load(args.model)
    prompt = "Write only the integer that is the product of 6 and 7."
    batch = tok.apply_chat_template([{"role": "user", "content": prompt}],
        return_tensors="pt", add_generation_prompt=True, return_dict=True).to("cuda")
    with torch.inference_mode():
        out = model.generate(**batch, max_new_tokens=12, do_sample=False)
    new = out[0, batch.input_ids.shape[1]:].tolist()
    files = {f.name: digest(f) for f in sorted(args.model.iterdir()) if f.is_file()}
    reply = tok.decode(new, skip_special_tokens=True)
    record = dict(model_path=str(args.model.resolve()), checkpoint_sha256=files,
        architecture=model.config.architectures, params=model.num_parameters(), dtype=str(model.dtype),
        layers=model.config.num_hidden_layers, hidden=model.config.hidden_size,
        python=platform.python_version(), system=platform.platform(), torch=torch.__version__,
        transformers=transformers.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0),
        bf16_supported=torch.cuda.is_bf16_supported(), peak_allocated=torch.cuda.max_memory_allocated(),
        peak_reserved=torch.cuda.max_memory_reserved(), smi=subprocess.check_output(["nvidia-smi",
        "--query-gpu=name,driver_version,memory.total,memory.used,memory.free", "--format=csv,noheader"],text=True).strip(),
        prompt=prompt, prompt_tokens=batch.input_ids.shape[1], generated_token_ids=new,
        response=reply, correct=reply.strip()=="42", training=False, quantized=False)
    args.out.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k:record[k] for k in ("model_path","params","gpu","response","correct")}))
