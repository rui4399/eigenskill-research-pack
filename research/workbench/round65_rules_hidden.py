from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def token_text(path: Path, tokenizer, length: int) -> str:
    ids = tokenizer(path.read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:length]
    return tokenizer.decode(ids, skip_special_tokens=True)


def structure_neutral(full: str) -> str:
    out, in_code = [], False
    for line in full.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            out.append(line)
        elif not s:
            out.append("")
        elif in_code:
            out.append("neutral_code_statement = True")
        elif s.startswith("#"):
            out.append(s.split(" ", 1)[0] + " Neutral reference section")
        elif s.startswith(("- ", "* ")):
            out.append(s[:2] + " Neutral reference item.")
        else:
            out.append("Neutral reference sentence with no task-specific procedure.")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--tasks", type=Path, required=True)
    p.add_argument("--behavior", type=Path, required=True)
    p.add_argument("--full", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference-tokens", type=int, default=450)
    p.add_argument("--max-length", type=int, default=512)
    p.add_argument("--relation", choices=["relevant", "irrelevant", "conflicting", "all"], default="relevant")
    args = p.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")
    tok = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
    tok.truncation_side = "left"
    model = AutoModelForCausalLM.from_pretrained(str(args.model), dtype=torch.bfloat16,
        device_map={"": "cuda:0"}, local_files_only=True, attn_implementation="sdpa").eval()
    all_tasks = json.loads(args.tasks.read_text(encoding="utf-8"))
    tasks = [r for r in all_tasks if args.relation == "all" or r["relation"] == args.relation]
    behavior = {(r["task_id"], r["condition"]): r for r in read_jsonl(args.behavior)}
    full = token_text(args.full, tok, args.reference_tokens)
    refs = {
        "format-control": "Use a neutral answer format. Choose exactly one option and record the selected label clearly.",
        "rules-only": "Core procedure: read the complete error and gather evidence. Reproduce the problem, state one hypothesis, test the smallest change, and verify the result before continuing.",
        "structure-control": structure_neutral(full),
    }
    hidden, metadata = {}, []
    layers = list(range(int(model.config.num_hidden_layers) + 1))
    with torch.inference_mode():
        for task in tasks:
            choices = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
            for condition, ref in refs.items():
                text = ("You are answering a process decision question. Choose exactly one best option.\n\n"
                        f"REFERENCE GUIDANCE:\n{ref}\nEND REFERENCE GUIDANCE\n\n"
                        f"Question: {task['rewrite']}\nOptions:\n{choices}\n\nThe best answer is:")
                batch = tok(text, return_tensors="pt", truncation=True, max_length=args.max_length).to("cuda")
                output = model(**batch, output_hidden_states=True, use_cache=False)
                key = f"{task['id']}|{condition}"
                hidden[key] = {str(layer): output.hidden_states[layer][0, -1].float().cpu() for layer in layers}
                b = behavior[(task["id"], condition)]
                metadata.append({"key": key, "task_id": task["id"], "pair_id": task["pair_id"], "relation": task["relation"],
                    "condition": condition, "correct": b["correct"], "margin": b["margin"],
                    "prompt_tokens": int(batch.input_ids.shape[1])})
                del output, batch
                torch.cuda.empty_cache()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(hidden, args.out.with_suffix(".hidden.pt"))
    args.out.with_suffix(".metadata.jsonl").write_text("".join(json.dumps(r) + "\n" for r in metadata), encoding="utf-8")
    args.out.with_suffix(".summary.json").write_text(json.dumps({"model": str(args.model), "dtype": "bfloat16",
        "quantized": False, "task_count": len(tasks), "row_count": len(metadata), "layers": layers,
        "hidden_keys": len(hidden), "reference_tokens": args.reference_tokens,
        "reference_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in refs.items()}}, indent=2), encoding="utf-8")
    print(json.dumps({"tasks": len(tasks), "rows": len(metadata), "hidden_keys": len(hidden)}))


if __name__ == "__main__":
    main()
