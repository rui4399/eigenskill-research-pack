from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import skill_interaction_probe as base


CONDITIONS = ["none", "format-control", "full", "rules", "format-matched", "paraphrase", "wrong", "placebo"]


def read_text(path: Path, tokenizer, limit: int | None = None) -> str:
    text = path.read_text(encoding="utf-8")
    if limit is None:
        return text
    ids = tokenizer(text, add_special_tokens=False).input_ids[:limit]
    return tokenizer.decode(ids, skip_special_tokens=True)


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
    p.add_argument("--max-length", type=int, default=512)
    p.add_argument("--skill-excerpt-tokens", type=int, default=450)
    args = p.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")
    tok = AutoTokenizer.from_pretrained(str(args.model), local_files_only=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    tok.truncation_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        str(args.model), dtype=torch.bfloat16, device_map={"": "cuda:0"},
        local_files_only=True, attn_implementation="sdpa"
    ).eval()
    all_tasks = json.loads(args.tasks.read_text(encoding="utf-8"))
    tasks = [t for t in all_tasks if t["skill_a"] == "systematic-debugging"]
    full = read_text(args.full, tok, args.skill_excerpt_tokens)
    refs = {
        "none": "(No Skill reference is provided.)",
        "format-control": "(No Skill content. Use the same question and choose the best answer.)",
        "full": full,
        "rules": read_text(args.rules, tok, args.skill_excerpt_tokens),
        "format-matched": read_text(args.format, tok, args.skill_excerpt_tokens),
        "paraphrase": read_text(args.paraphrase, tok, args.skill_excerpt_tokens),
        "wrong": read_text(args.wrong, tok, args.skill_excerpt_tokens),
        "placebo": read_text(args.placebo, tok, args.skill_excerpt_tokens),
    }
    rows = []
    for task in tasks:
        for condition in CONDITIONS:
            scores = base.score_options(
                model, tok, prompt(task, refs[condition]), task["options"],
                "cuda", max_length=args.max_length, option_batch_size=1
            )
            rows.append({
                "task_id": task["id"], "scenario": task["scenario"],
                "group": task["group"], "split": task["split"],
                "condition": condition,
                **base.decision_from_scores(scores, task["gold"]),
            })
            del scores
            torch.cuda.empty_cache()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    jsonl = args.out.with_suffix(".jsonl")
    jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    meta = {
        "experiment": "round37_systematic_debugging_control_decomposition",
        "model": str(args.model), "dtype": "bfloat16", "quantized": False,
        "task_count": len(tasks), "row_count": len(rows), "conditions": CONDITIONS,
        "max_length": args.max_length, "skill_excerpt_tokens": args.skill_excerpt_tokens,
        "sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in refs.items()},
        "rows": str(jsonl),
    }
    args.out.with_suffix(".summary.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
