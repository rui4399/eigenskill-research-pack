#!/usr/bin/env python3
"""Minimal real-model EigenSkill probe.

Runs three prompt conditions (real skill, no skill, control text), records the
last-token hidden state, estimates split-half stability, and compares an
equal-L2 targeted direction against an equal-L2 random direction. It never
creates a synthetic model or labels synthetic output as pretrained evidence.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def read_skill(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return text[:12000]


def prompts(skill: str, n: int) -> list[tuple[str, str]]:
    tasks = [
        "Answer with exactly A or B. Is 17 greater than 9? A means yes; B means no.",
        "Answer with exactly A or B. Is water wet under ordinary conditions? A means yes; B means no.",
        "Answer with exactly A or B. Is 2 an even number? A means yes; B means no.",
        "Answer with exactly A or B. Is 11 less than 3? A means yes; B means no.",
    ][:n]
    out = []
    for task in tasks:
        out.extend([
            ("skill", skill + "\n\n" + task),
            ("no_skill", task),
            ("control", "You are a helpful assistant. Ignore any special procedure.\n\n" + task),
        ])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--skill", required=True, type=Path)
    ap.add_argument("--out", default="eigenskill_real_results.json")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--layer", type=int, default=-1, help="-1 selects the middle transformer layer")
    ap.add_argument("--n-tasks", type=int, default=4)
    ap.add_argument("--max-length", type=int, default=512)
    args = ap.parse_args()
    if not args.skill.exists():
        raise SystemExit(f"skill file not found: {args.skill}")

    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA requested but torch.cuda.is_available() is false")
    dtype = torch.float16 if device == "cuda" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype).to(device).eval()
    layers = model.model.layers
    layer_index = args.layer if args.layer >= 0 else len(layers) // 2
    if not 0 <= layer_index < len(layers):
        raise SystemExit(f"layer must be in [0,{len(layers)-1}]")

    captured: list[torch.Tensor] = []
    def capture(_module, _inputs, output):
        hidden = output[0] if isinstance(output, tuple) else output
        captured.append(hidden[:, -1, :].detach().float().cpu())
    handle = layers[layer_index].register_forward_hook(capture)
    rows = []
    skill = read_skill(args.skill)
    with torch.no_grad():
        for condition, prompt in prompts(skill, args.n_tasks):
            batch = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=args.max_length).to(device)
            before = len(captured)
            logits = model(**batch).logits[0, -1].float().cpu()
            state = captured[-1][0]
            rows.append({"condition": condition, "state": state, "margin": float(logits[tokenizer("A", add_special_tokens=False).input_ids[-1]] - logits[tokenizer("B", add_special_tokens=False).input_ids[-1]])})
            assert len(captured) == before + 1
    handle.remove()

    by = {k: torch.stack([r["state"] for r in rows if r["condition"] == k]) for k in ("skill", "no_skill", "control")}
    half = max(1, args.n_tasks // 2)
    paired_delta = by["skill"] - by["no_skill"]
    direction_raw = paired_delta[:half].mean(0) - paired_delta[half:].mean(0)
    if direction_raw.norm().item() == 0.0:
        direction_raw = paired_delta.mean(0)
    direction = torch.nn.functional.normalize(direction_raw, dim=0)
    random.seed(0)
    random_direction = torch.randn_like(direction)
    random_direction = torch.nn.functional.normalize(random_direction, dim=0)
    cosine = torch.nn.functional.cosine_similarity(by["skill"][:half].mean(0), by["skill"][half:].mean(0), dim=0).item()

    baseline_skill_margin = sum(r["margin"] for r in rows if r["condition"] == "skill") / len(by["skill"])

    def intervention(direction: torch.Tensor) -> float:
        deltas = []
        scale = float(by["skill"].std().item())
        def edit(_module, _inputs, output):
            hidden = output[0] if isinstance(output, tuple) else output
            hidden = hidden.clone()
            hidden[:, -1, :] += direction.to(hidden.device, hidden.dtype) * scale
            return (hidden, *output[1:]) if isinstance(output, tuple) else hidden
        h = layers[layer_index].register_forward_hook(edit)
        with torch.no_grad():
            for condition, prompt in prompts(skill, args.n_tasks):
                if condition != "skill":
                    continue
                batch = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=args.max_length).to(device)
                logits = model(**batch).logits[0, -1].float().cpu()
                a = tokenizer("A", add_special_tokens=False).input_ids[-1]
                b = tokenizer("B", add_special_tokens=False).input_ids[-1]
                deltas.append(float(logits[a] - logits[b]))
        h.remove()
        return sum(deltas) / len(deltas) - baseline_skill_margin

    result = {
        "model": args.model, "pretrained_model_required": True,
        "skill_file": str(args.skill), "device": device, "layer": layer_index,
        "conditions": {k: {"count": len(v), "mean_margin": sum(r["margin"] for r in rows if r["condition"] == k) / len(v)} for k, v in by.items()},
        "skill_split_half_cosine": cosine,
        "equal_norm_intervention": {"targeted_delta_margin": intervention(direction), "random_delta_margin": intervention(random_direction), "norm": float(direction.norm().item())},
        "claim_boundary": "Results are valid only if this run loads the named pretrained checkpoint; no synthetic fallback exists.",
    }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
