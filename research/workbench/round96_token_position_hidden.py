from __future__ import annotations

import argparse
import json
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


def make_prompt(task: dict[str, Any], ref: str) -> str:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    return (
        "Choose exactly one best option.\n\nReference guidance:\n" + ref
        + "\n\nQuestion: " + task["rewrite"]
        + "\n\nOptions:\n" + options
        + "\n\nReturn exactly one uppercase option letter."
    )


def positions(tok: Any, text: str) -> dict[str, int]:
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    offsets = enc["offset_mapping"]
    ref0 = text.index("Reference guidance:") + len("Reference guidance:")
    q0 = text.index("Question: ") + len("Question: ")
    q1 = text.index("\n\nOptions:")
    o0 = text.index("Options:") + len("Options:")
    def last_in(a: int, b: int) -> int:
        xs = [i for i, (s, e) in enumerate(offsets) if e > s and s >= a and e <= b]
        if not xs:
            raise RuntimeError(f"cannot locate token interval {a}:{b}")
        return xs[-1]
    def first_after(a: int) -> int:
        xs = [i for i, (s, e) in enumerate(offsets) if e > s and s >= a]
        if not xs:
            raise RuntimeError(f"cannot locate token after {a}")
        return xs[0]
    return {"reference_end": last_in(ref0, q0), "question_end": last_in(q0, q1), "options_start": first_after(o0)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--behavior", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-length", type=int, default=512)
    args = ap.parse_args()
    device = "cuda:0"
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16, device_map={"": device},
        local_files_only=True, attn_implementation="sdpa"
    ).eval()
    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    behavior = {}
    for line in Path(args.behavior).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            behavior[f"{row['task_id']}|{row['condition']}"] = row
    hidden: dict[str, dict[str, dict[str, list[float]]]] = {}
    meta: list[dict[str, Any]] = []
    for task in tasks:
        tid = task["id"]
        for condition, ref in (("format-control", FORMAT), ("rules-only", RULES)):
            text = make_prompt(task, ref)
            enc = tok(text, add_special_tokens=False, truncation=True, max_length=args.max_length,
                      return_offsets_mapping=True, return_tensors="pt")
            offsets = enc.pop("offset_mapping")[0].tolist()
            # Recompute against the truncated text offsets; all task prompts fit this budget.
            pos = positions(tok, text)
            if max(pos.values()) >= enc["input_ids"].shape[1]:
                raise RuntimeError(f"position outside encoded sequence: {tid} {pos}")
            batch = {k: v.to(device) for k, v in enc.items()}
            with torch.inference_mode():
                out = model(**batch, output_hidden_states=True, use_cache=False)
            key = f"{tid}|{condition}"
            hidden[key] = {}
            for layer in range(len(out.hidden_states)):
                hidden[key][str(layer)] = {
                    name: out.hidden_states[layer][0, p].float().cpu().tolist()
                    for name, p in pos.items()
                }
            for name, p in pos.items():
                b = behavior.get(f"{tid}|{condition}")
                if b is not None:
                    meta.append({"key": f"{tid}|{condition}|{name}", "task_id": tid,
                                 "pair_id": task.get("pair_id"), "condition": condition,
                                 "position": name, "correct": bool(b["correct"]),
                                 "margin": float(b["margin"]), "token_position": p})
            del out, enc, batch
            torch.cuda.empty_cache()
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(hidden, out.with_suffix(".hidden.pt"))
    out.with_suffix(".metadata.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in meta), encoding="utf-8")
    out.with_suffix(".summary.json").write_text(json.dumps({"tasks": len(tasks), "conditions": 2,
        "layers": len(next(iter(hidden.values()))), "positions": ["reference_end", "question_end", "options_start"],
        "dtype": "float32 saved from BF16 model", "quantized": False}, indent=2), encoding="utf-8")
    print(json.dumps({"tasks": len(tasks), "keys": len(hidden), "metadata": len(meta)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
