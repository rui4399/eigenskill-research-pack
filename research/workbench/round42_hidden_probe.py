from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import round38_position_control_probe as base


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def token_text(path: Path, tokenizer, length: int) -> str:
    text = path.read_text(encoding="utf-8")
    ids = tokenizer(text, add_special_tokens=False).input_ids[:length]
    filler = tokenizer(" Record the evidence and verify the result before completion.", add_special_tokens=False).input_ids
    if len(ids) < length:
        ids = (ids + filler * ((length - len(ids)) // max(1, len(filler)) + 2))[:length]
    return tokenizer.decode(ids, skip_special_tokens=True)


def padded_text(text: str, tokenizer, length: int) -> str:
    ids = tokenizer(text, add_special_tokens=False).input_ids
    filler = tokenizer(" Record the evidence and verify the result before completion.", add_special_tokens=False).input_ids
    if len(ids) < length:
        ids = (ids + filler * ((length - len(ids)) // max(1, len(filler)) + 2))[:length]
    return tokenizer.decode(ids[:length], skip_special_tokens=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--tasks", type=Path, required=True)
    p.add_argument("--behavior", type=Path, required=True)
    p.add_argument("--full", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference-tokens", type=int, default=450)
    p.add_argument("--max-length", type=int, default=512)
    args = p.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")

    tokenizer = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.truncation_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        str(args.model), dtype=torch.bfloat16, device_map={"": "cuda:0"},
        local_files_only=True, attn_implementation="sdpa",
    ).eval()
    tasks = [r for r in json.loads(args.tasks.read_text(encoding="utf-8")) if r["relation"] == "relevant"]
    behavior = {(r["task_id"], r["condition"]): r for r in read_jsonl(args.behavior)}
    refs = {
        "full": token_text(args.full, tokenizer, args.reference_tokens),
        "format-control": padded_text(
            "Use a neutral answer format. Choose exactly one option and record the selected label clearly.",
            tokenizer, args.reference_tokens,
        ),
    }
    hidden = {}
    metadata = []
    layers = list(range(int(model.config.num_hidden_layers) + 1))
    with torch.inference_mode():
        for task in tasks:
            for condition in ("format-control", "full"):
                ref = refs[condition]
                choices = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
                text = (
                    "You are answering a process decision question. Choose exactly one best option.\n\n"
                    f"REFERENCE GUIDANCE:\n{ref}\nEND REFERENCE GUIDANCE\n\n"
                    f"Question: {task['rewrite']}\nOptions:\n{choices}\n\nThe best answer is:"
                )
                batch = tokenizer(text, return_tensors="pt", truncation=True, max_length=args.max_length).to("cuda")
                output = model(**batch, output_hidden_states=True, use_cache=False)
                key = f"{task['id']}|{condition}"
                hidden[key] = {str(layer): output.hidden_states[layer][0, -1].float().cpu() for layer in layers}
                b = behavior[(task["id"], condition)]
                metadata.append({
                    "key": key, "task_id": task["id"], "pair_id": task["pair_id"],
                    "position_variant": task["position_variant"], "relation": task["relation"],
                    "condition": condition, "correct": b["correct"], "prediction": b["prediction"],
                    "margin": b["margin"], "prompt_tokens": int(batch.input_ids.shape[1]),
                })
                del output, batch
                torch.cuda.empty_cache()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(hidden, args.out.with_suffix(".hidden.pt"))
    args.out.with_suffix(".metadata.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in metadata), encoding="utf-8"
    )
    summary = {
        "model": str(args.model), "dtype": "bfloat16", "quantized": False,
        "task_count": len(tasks), "pair_count": len({r["pair_id"] for r in tasks}),
        "row_count": len(metadata), "layers": layers, "hidden_keys": len(hidden),
        "reference_tokens": args.reference_tokens, "max_length": args.max_length,
        "reference_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in refs.items()},
        "hidden_file": str(args.out.with_suffix(".hidden.pt")),
    }
    args.out.with_suffix(".summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
