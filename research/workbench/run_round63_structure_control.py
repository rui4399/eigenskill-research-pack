from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def read_ref(path: str, tokenizer: Any) -> str:
    ids = tokenizer(Path(path).read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:450]
    return tokenizer.decode(ids, skip_special_tokens=True)


def fit_length(text: str, tokenizer: Any, target_tokens: int) -> str:
    filler = "\nReference paragraph with neutral procedural wording and no case-specific rule."
    out = text
    while len(tokenizer(out, add_special_tokens=False).input_ids) < target_tokens:
        out += filler
    ids = tokenizer(out, add_special_tokens=False).input_ids[:target_tokens]
    return tokenizer.decode(ids, skip_special_tokens=True)


def structure_neutral_control(full_text: str, tokenizer: Any, target_tokens: int) -> str:
    """Keep rough Markdown shape while replacing semantic content with neutral text."""
    lines = full_text.splitlines()
    out = []
    in_code = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            out.append(line)
        elif not stripped:
            out.append("")
        elif in_code:
            out.append("neutral_code_statement = True")
        elif stripped.startswith("#"):
            prefix = line[: len(line) - len(line.lstrip())]
            hashes = stripped.split(" ", 1)[0]
            out.append(f"{prefix}{hashes} Neutral reference section")
        elif stripped.startswith(("- ", "* ")):
            prefix = line[: len(line) - len(line.lstrip())]
            out.append(f"{prefix}{stripped[:2]} Neutral reference item.")
        elif stripped[:2].isdigit() and stripped[2:3] in ".)":
            out.append("Neutral reference step with no task-specific rule.")
        else:
            out.append("Neutral reference sentence with no task-specific procedure.")
    shaped = "\n".join(out)
    return fit_length(shaped, tokenizer, target_tokens)


def make_prompt(task: dict[str, Any], ref: str) -> str:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    return (
        "Choose exactly one best option.\n\nReference guidance:\n" + ref +
        "\n\nQuestion: " + task["rewrite"] + "\n\nOptions:\n" + options +
        "\n\nReturn exactly one uppercase option letter."
    )


def score(model: Any, tokenizer: Any, prompt: str, options: dict[str, str], device: str, max_length: int) -> dict[str, float]:
    prefix_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    answer_ids = {label: tokenizer(" " + text, add_special_tokens=False)["input_ids"] for label, text in options.items()}
    required = len(prefix_ids) + max(map(len, answer_ids.values()))
    if required > max_length:
        raise ValueError(f"Prompt and complete candidate need {required} tokens, limit {max_length}; refusing silent truncation")
    out = {}
    # Score one option at a time. This keeps the VRAM peak below the guard on
    # the 0.8B model while preserving exactly the same token-average score.
    for label, raw_ids in answer_ids.items():
        ids = prefix_ids + raw_ids
        input_ids = torch.tensor([ids], dtype=torch.long, device=device)
        with torch.inference_mode():
            logits = model(input_ids=input_ids, use_cache=False).logits.float()
            log_probs = torch.log_softmax(logits, dim=-1)
        n = len(ids) - len(prefix_ids)
        pred = log_probs[0, len(prefix_ids) - 1: len(prefix_ids) - 1 + n]
        target = input_ids[0, len(prefix_ids): len(prefix_ids) + n]
        out[label] = float(pred.gather(1, target[:, None]).squeeze(1).mean().item())
        del input_ids, logits, log_probs
    return out


def decision(scores: dict[str, float], gold: str) -> tuple[str, bool, float]:
    ordered = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return ordered[0][0], ordered[0][0] == gold, ordered[0][1] - ordered[1][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--full-skill", required=True)
    ap.add_argument("--wrong-skill", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-length", type=int, default=1024)
    args = ap.parse_args()
    device = "cuda:0"
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16, device_map={"": device}, local_files_only=True, attn_implementation="sdpa"
    ).eval()
    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    refs = {
        "format-control": "(No Skill content. Use the same question and choose the best answer.)",
        "full": read_ref(args.full_skill, tok),
        "wrong": read_ref(args.wrong_skill, tok),
    }
    full_tokens = len(tok(refs["full"], add_special_tokens=False).input_ids)
    refs["length-control"] = fit_length(
        "Neutral reference text. It contains no debugging rule, recommendation, or task-specific procedure.", tok, full_tokens
    )
    refs["structure-control"] = structure_neutral_control(refs["full"], tok, full_tokens)
    refs["rules-only"] = (
        "Core procedure: before proposing a fix, read the complete error and gather evidence. "
        "Reproduce the problem consistently when possible. Check recent changes and trace the failing data flow. "
        "State one hypothesis, test it with the smallest change, and verify the result before continuing. "
        "Do not guess or apply symptom fixes before identifying a root cause."
    )
    rows = []
    for task in tasks:
        for condition, ref in refs.items():
            scores = score(model, tok, make_prompt(task, ref), task["options"], device, args.max_length)
            pred, correct, margin = decision(scores, task["gold"])
            prompt_tokens = len(tok(make_prompt(task, ref), add_special_tokens=False).input_ids)
            answer_tokens = {k: len(tok(" " + v, add_special_tokens=False).input_ids) for k, v in task["options"].items()}
            rows.append({"task_id": task["id"], "pair_id": task.get("pair_id"), "position_variant": task.get("position_variant"),
                         "relation": task.get("relation"), "condition": condition, "gold": task["gold"],
                         "prediction": pred, "correct": correct, "margin": margin, "scores": scores,
                         "prompt_tokens": prompt_tokens, "answer_tokens_scored": answer_tokens,
                         "question_and_options_retained": True, "answer_instruction_retained": True})
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({"model": args.model, "tasks": len(tasks), "rows": len(rows), "dtype": "torch.bfloat16", "quantized": False,
                                                         "conditions": list(refs), "full_sha256": hashlib.sha256(refs["full"].encode()).hexdigest(), "wrong_sha256": hashlib.sha256(refs["wrong"].encode()).hexdigest()}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"model": args.model, "tasks": len(tasks), "rows": len(rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
