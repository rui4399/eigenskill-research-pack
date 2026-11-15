"""Offline analysis for hidden states collected by run_real_skills.py.

This script does not claim that a condition delta is a causal Skill feature.
It reports separation, norm, and split-half stability so a later direct edit
can be rejected when the representation signal is unstable or placebo-like.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import torch
import torch.nn.functional as F


CONDITIONS = ("none", "primary", "placebo", "double")
CONTRASTS = {
    "primary_minus_none": ("primary", "none"),
    "placebo_minus_none": ("placebo", "none"),
    "double_minus_none": ("double", "none"),
}


def mean(values: Iterable[float]) -> float:
    values = list(values)
    return float(sum(values) / len(values)) if values else float("nan")


def cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(F.cosine_similarity(a.float().reshape(1, -1), b.float().reshape(1, -1)).item())


def parse_key(key: str) -> Tuple[str, str, str]:
    task_id, condition, prompt_field = key.split("|", 2)
    if condition not in CONDITIONS:
        raise ValueError(f"unexpected condition in {key!r}")
    return task_id, condition, prompt_field


def analyze(hidden: Dict[str, Dict[str, torch.Tensor]]) -> dict:
    records: Dict[Tuple[str, str], Dict[str, torch.Tensor]] = {}
    task_ids = set()
    layers = set()
    prompt_fields = set()
    for key, layer_map in hidden.items():
        task_id, condition, prompt_field = parse_key(key)
        task_ids.add(task_id)
        prompt_fields.add(prompt_field)
        for layer, value in layer_map.items():
            layers.add(int(layer))
            records[(task_id, condition, prompt_field)] = {
                str(layer): value.detach().float().cpu() for layer, value in layer_map.items()
            }

    if len(prompt_fields) != 1:
        raise ValueError(f"expected one prompt field, got {sorted(prompt_fields)}")
    prompt_field = next(iter(prompt_fields))
    ordered_tasks = sorted(task_ids)
    ordered_layers = sorted(layers)
    half_a = set(ordered_tasks[::2])
    half_b = set(ordered_tasks[1::2])

    result = {
        "n_tasks": len(ordered_tasks),
        "conditions": list(CONDITIONS),
        "layers": ordered_layers,
        "prompt_field": prompt_field,
        "pairwise_hidden_cosine": {},
        "contrasts": {},
        "cross_contrast_cosine": {},
    }

    for layer in ordered_layers:
        layer_key = str(layer)
        vectors = {
            (task, condition): records[(task, condition, prompt_field)][layer_key]
            for task in ordered_tasks
            for condition in CONDITIONS
        }
        pairwise = {}
        for i, left in enumerate(CONDITIONS):
            for right in CONDITIONS[i + 1 :]:
                values = [cosine(vectors[(task, left)], vectors[(task, right)]) for task in ordered_tasks]
                pairwise[f"{left}_vs_{right}"] = {
                    "mean": mean(values),
                    "min": float(min(values)),
                    "max": float(max(values)),
                    "n": len(values),
                }
        result["pairwise_hidden_cosine"][layer_key] = pairwise

        deltas = {}
        for name, (with_skill, without_skill) in CONTRASTS.items():
            per_task = [vectors[(task, with_skill)] - vectors[(task, without_skill)] for task in ordered_tasks]
            norms = [float(v.norm().item()) for v in per_task]
            mean_delta = torch.stack(per_task).mean(dim=0)
            a_delta = torch.stack([per_task[ordered_tasks.index(t)] for t in sorted(half_a)]).mean(dim=0)
            b_delta = torch.stack([per_task[ordered_tasks.index(t)] for t in sorted(half_b)]).mean(dim=0)
            deltas[name] = {
                "mean_l2": mean(norms),
                "median_l2": float(torch.tensor(norms).median().item()),
                "mean_delta_l2": float(mean_delta.norm().item()),
                "split_half_cosine": cosine(a_delta, b_delta),
                "split_half_a_l2": float(a_delta.norm().item()),
                "split_half_b_l2": float(b_delta.norm().item()),
                "n": len(per_task),
            }
        result["contrasts"][layer_key] = deltas

        cross = {}
        delta_vectors = {
            name: torch.stack(
                [
                    vectors[(task, with_skill)] - vectors[(task, without_skill)]
                    for task in ordered_tasks
                ]
            ).mean(dim=0)
            for name, (with_skill, without_skill) in CONTRASTS.items()
        }
        names = list(delta_vectors)
        for i, left in enumerate(names):
            for right in names[i + 1 :]:
                cross[f"{left}_vs_{right}"] = cosine(delta_vectors[left], delta_vectors[right])
        result["cross_contrast_cosine"][layer_key] = cross

    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hidden", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    hidden = torch.load(args.hidden, map_location="cpu", weights_only=False)
    result = analyze(hidden)
    result["hidden_file"] = str(args.hidden)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
