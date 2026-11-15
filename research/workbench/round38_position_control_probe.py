from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import skill_interaction_probe as base


CONDITIONS = ["none", "format-control", "full", "rules", "format-matched", "paraphrase", "wrong", "placebo"]


def token_text(path: Path, tokenizer, length: int) -> str:
    text = path.read_text(encoding="utf-8")
    ids = tokenizer(text, add_special_tokens=False).input_ids[:length]
    if len(ids) < length:
        filler = tokenizer(" Record the evidence and verify the result before completion.", add_special_tokens=False).input_ids
        ids = (ids + (filler * ((length - len(ids)) // max(1, len(filler)) + 2)))[:length]
    return tokenizer.decode(ids, skip_special_tokens=True)


def padded_text(text: str, tokenizer, length: int) -> str:
    ids = tokenizer(text, add_special_tokens=False).input_ids
    filler = tokenizer(" Record the evidence and verify the result before completion.", add_special_tokens=False).input_ids
    if len(ids) < length:
        ids = ids + filler * ((length - len(ids)) // max(1, len(filler)) + 2)
    return tokenizer.decode(ids[:length], skip_special_tokens=True)


def prompt(task: dict, ref: str) -> str:
    choices = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    return (
        "You are answering a process decision question. Choose exactly one best option.\n\n"
        f"REFERENCE GUIDANCE:\n{ref}\nEND REFERENCE GUIDANCE\n\n"
        f"Question: {task['rewrite']}\nOptions:\n{choices}\n\nThe best answer is:"
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--tasks", type=Path, required=True)
    p.add_argument("--full", type=Path, required=True)
    p.add_argument("--rules", type=Path, required=True)
    p.add_argument("--format", type=Path, required=True)
    p.add_argument("--paraphrase", type=Path, required=True)
    p.add_argument("--wrong", type=Path, required=True)
    p.add_argument("--placebo", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference-tokens", type=int, default=450)
    p.add_argument("--max-length", type=int, default=512)
    p.add_argument("--conditions", default=",".join(CONDITIONS))
    p.add_argument("--option-batch-size", type=int, default=4)
    args = p.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")
    tokenizer = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.truncation_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        str(args.model), dtype=torch.bfloat16, device_map={"": "cuda:0"},
        local_files_only=True, attn_implementation="sdpa"
    ).eval()
    tasks = json.loads(args.tasks.read_text(encoding="utf-8"))
    raw = {
        "full": args.full, "rules": args.rules, "format-matched": args.format,
        "paraphrase": args.paraphrase, "wrong": args.wrong, "placebo": args.placebo,
    }
    refs = {name: token_text(path, tokenizer, args.reference_tokens) for name, path in raw.items()}
    # Keep the controls distinct while giving them the same token budget.
    refs["none"] = padded_text(
        "No domain guidance is supplied. Inspect the question and select the option supported by the evidence.",
        tokenizer, args.reference_tokens,
    )
    refs["format-control"] = padded_text(
        "Use a neutral answer format. Choose exactly one option and record the selected label clearly.",
        tokenizer, args.reference_tokens,
    )
    selected_conditions = [x.strip() for x in args.conditions.split(",") if x.strip()]
    if any(x not in CONDITIONS for x in selected_conditions):
        raise SystemExit(f"unknown condition in {selected_conditions}")
    rows = []
    for task in tasks:
        for condition in selected_conditions:
            scores = base.score_options(
                model, tokenizer, prompt(task, refs[condition]), task["options"],
                "cuda", max_length=args.max_length, option_batch_size=args.option_batch_size
            )
            rows.append({
                "task_id": task["id"], "pair_id": task["pair_id"],
                "position_variant": task["position_variant"], "scenario": task["scenario"],
                "group": task["group"], "split": task["split"], "condition": condition,
                **base.decision_from_scores(scores, task["gold"]),
            })
            del scores
            torch.cuda.empty_cache()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    jsonl = args.out.with_suffix(".jsonl")
    jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    meta = {
        "experiment": "round38_position_and_length_control",
        "model": str(args.model), "dtype": "bfloat16", "quantized": False,
        "task_count": len(tasks), "pair_count": len({t['pair_id'] for t in tasks}),
        "row_count": len(rows), "conditions": selected_conditions,
        "reference_tokens": args.reference_tokens, "max_length": args.max_length,
        "reference_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in refs.items()},
        "rows": str(jsonl),
    }
    args.out.with_suffix(".summary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
