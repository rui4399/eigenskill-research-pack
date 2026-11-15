"""Direct, no-gradient weight edits for the real Skill benchmark.

This is a small local analogue of the projection edits documented in the
MIT weight-space-programming logs.  It is deliberately an experiment, not a
claim that the discovered direction is a Skill circuit:

    W' = W + strength * u (u^T W)

where ``u`` is estimated from real Skill versus no-Skill prompt activations
on the calibration split.  The evaluation split is held out.  Placebo and
random equal-norm directions are included as controls, and only selected
BF16 tensors are changed in memory.  No gradient, optimizer, or quantization
is used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from experiments.eigenskill_real_skills import run_real_skills as bench  # noqa: E402


DEVICE = "cuda:0"
CONDITIONS = ("none", "primary", "placebo", "double")


def sha256_tensor(tensor: torch.Tensor) -> str:
    data = tensor.detach().float().cpu().contiguous().numpy().tobytes()
    return hashlib.sha256(data).hexdigest()


def model_batch(tokenizer, prompt: str):
    kwargs = {
        "return_tensors": "pt",
        "add_generation_prompt": True,
        "return_dict": True,
        "enable_thinking": False,
    }
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}], **kwargs
    ).to(DEVICE)


def layer_map(model, layer_indices: list[int]) -> dict[int, Any]:
    layers = model.model.layers
    return {index: layers[index] for index in layer_indices}


def capture_last_states(model, tokenizer, prompts: list[str], layer_indices: list[int]) -> list[dict[int, torch.Tensor]]:
    """Capture the post-block last-token states without retaining graphs."""
    layers = layer_map(model, layer_indices)
    captured: dict[int, torch.Tensor] = {}
    handles = []

    def make_hook(index: int):
        def hook(_module: Any, _inputs: Any, output: Any):
            hidden = output[0] if isinstance(output, tuple) else output
            captured[index] = hidden[0, -1].detach().float().cpu()
            return output

        return hook

    for index, layer in layers.items():
        handles.append(layer.register_forward_hook(make_hook(index)))
    states: list[dict[int, torch.Tensor]] = []
    try:
        with torch.inference_mode():
            for prompt in prompts:
                batch = model_batch(tokenizer, prompt)
                captured.clear()
                model(**batch, use_cache=False)
                states.append({index: captured[index].clone() for index in layer_indices})
                del batch
    finally:
        for handle in handles:
            handle.remove()
    return states


def normalized(value: torch.Tensor) -> torch.Tensor:
    value = value.float()
    norm = value.norm()
    if not torch.isfinite(norm) or float(norm) == 0.0:
        raise ValueError("cannot normalize a non-finite or zero direction")
    return value / norm


def build_directions(model, tokenizer, items: list[dict], skill_texts: dict[str, str], layers: list[int]):
    calibration = [item for item in items if item["split"] == "calibration"]
    prompt_groups: list[tuple[dict, dict[str, str]]] = []
    prompts: list[str] = []
    for item in calibration:
        group = {}
        for condition in ("none", "primary", "placebo"):
            prompt, _ = bench.make_prompt(item, condition, tokenizer, skill_texts, "task")
            group[condition] = prompt
            prompts.append(prompt)
        prompt_groups.append((item, group))

    states = capture_last_states(model, tokenizer, prompts, layers)
    directions: dict[str, dict[int, torch.Tensor]] = {
        "primary_minus_none": {},
        "placebo_minus_none": {},
        "random_equal_norm": {},
    }
    cursor = 0
    for layer in layers:
        primary_deltas = []
        placebo_deltas = []
        for _item, _group in prompt_groups:
            none_state = states[cursor][layer]
            primary_state = states[cursor + 1][layer]
            placebo_state = states[cursor + 2][layer]
            primary_deltas.append(primary_state - none_state)
            placebo_deltas.append(placebo_state - none_state)
            cursor += 3
        directions["primary_minus_none"][layer] = normalized(torch.stack(primary_deltas).mean(dim=0))
        directions["placebo_minus_none"][layer] = normalized(torch.stack(placebo_deltas).mean(dim=0))
        torch.manual_seed(20261106 + layer)
        directions["random_equal_norm"][layer] = normalized(torch.randn_like(directions["primary_minus_none"][layer]))
        cursor -= len(prompt_groups) * 3
    return directions


def apply_projection_edit(
    weight: torch.Tensor,
    direction: torch.Tensor,
    strength: float,
    target_relative_frobenius: float | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Return edited weight and the exact post-BF16 delta, without gradients."""
    base = weight.detach().float()
    u = direction.to(device=base.device, dtype=base.dtype)
    projection = u @ base
    delta = float(strength) * u[:, None] * projection[None, :]
    if target_relative_frobenius is not None:
        requested = float(target_relative_frobenius) * base.norm()
        delta_norm = delta.norm()
        if not torch.isfinite(delta_norm) or float(delta_norm) == 0.0:
            raise ValueError("cannot equalize a zero or non-finite projection delta")
        delta = delta * (requested / delta_norm)
    proposed = base + delta
    edited = proposed.to(dtype=weight.dtype)
    actual_delta = edited.float() - base
    return edited, actual_delta


def evaluate(model, tokenizer, items: list[dict], skill_texts: dict[str, str], split: str, max_new_tokens: int) -> dict:
    selected = [item for item in items if item["split"] == split]
    rows = []
    with torch.inference_mode():
        for item in selected:
            for condition in CONDITIONS:
                prompt, prompt_tokens = bench.make_prompt(item, condition, tokenizer, skill_texts, "task")
                batch = model_batch(tokenizer, prompt)
                generated = model.generate(
                    **batch,
                    do_sample=False,
                    max_new_tokens=max_new_tokens,
                    return_dict_in_generate=True,
                )
                new_ids = generated.sequences[0, batch.input_ids.shape[1] :].tolist()
                response = tokenizer.decode(new_ids, skip_special_tokens=True)
                predicted = bench.parse_letter(response)
                rows.append(
                    {
                        "task_id": item["id"],
                        "scenario": item["scenario"],
                        "group": item["group"],
                        "split": item["split"],
                        "condition": condition,
                        "skill_a": item["skill_a"],
                        "skill_b": item["skill_b"],
                        "prompt_tokens": int(prompt_tokens),
                        "generated_tokens": int(len(new_ids)),
                        "response": response,
                        "predicted": predicted,
                        "gold": item["gold"],
                        "joint_correct": bool(predicted == item["gold"]),
                        "behavior_correct": bool(predicted in item["behavior_ok"]),
                        "outcome_correct": bool(predicted in item["outcome_ok"]),
                    }
                )
                del generated, batch
                torch.cuda.empty_cache()
    return {"summary": bench.summarize(rows), "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--eval-split", choices=("validation", "test"), default="validation")
    parser.add_argument("--max-new-tokens", type=int, default=8)
    parser.add_argument("--skill-excerpt-chars", type=int, default=2400)
    parser.add_argument("--layers", type=int, nargs="+", default=[14, 21])
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument(
        "--target-relative-frobenius", type=float, default=None,
        help="Scale every projection delta to this exact pre-BF16 ||delta||_F/||W||_F.",
    )
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    bench.DATA.run_builtin_leakage_checks()
    items = list(bench.DATA.items())
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        dtype=torch.bfloat16,
        device_map={"": DEVICE},
        local_files_only=True,
        attn_implementation="sdpa",
    ).eval()
    if getattr(model, "is_quantized", False) or getattr(model.config, "quantization_config", None):
        raise SystemExit("quantized checkpoint rejected")
    if any(parameter.dtype != torch.bfloat16 or parameter.device.type != "cuda" for parameter in model.parameters()):
        raise SystemExit("expected unquantized BF16 CUDA parameters")

    source_texts = {
        "verification-before-completion": bench.read_skill("verify"),
        "systematic-debugging": bench.read_skill("debug"),
        "cross-runtime-path-resolution": bench.read_skill("path"),
        "windows-shell-encoding-hygiene": bench.read_skill("encoding"),
        "placebo": bench.read_skill("placebo"),
    }
    skill_texts = {key: value[: args.skill_excerpt_chars] for key, value in source_texts.items()}
    directions = build_directions(model, tokenizer, items, skill_texts, args.layers)
    torch.save(
        {name: {str(layer): value for layer, value in layer_map.items()} for name, layer_map in directions.items()},
        args.out_dir / "directions.pt",
    )

    if args.target_relative_frobenius is None:
        variants = [
            {"name": "base", "direction": None, "layer": None, "strength": 0.0},
            {"name": "primary_remove_1_layer14", "direction": "primary_minus_none", "layer": 14, "strength": -1.0},
            {"name": "placebo_remove_1_layer14", "direction": "placebo_minus_none", "layer": 14, "strength": -1.0},
            {"name": "random_remove_1_layer14", "direction": "random_equal_norm", "layer": 14, "strength": -1.0},
            {"name": "primary_amplify_half_layer14", "direction": "primary_minus_none", "layer": 14, "strength": 0.5},
            {"name": "primary_remove_1_layer21", "direction": "primary_minus_none", "layer": 21, "strength": -1.0},
        ]
    else:
        variants = [
            {"name": "base", "direction": None, "layer": None, "strength": 0.0},
            {"name": "primary_equal_remove_layer14", "direction": "primary_minus_none", "layer": 14, "strength": -1.0},
            {"name": "placebo_equal_remove_layer14", "direction": "placebo_minus_none", "layer": 14, "strength": -1.0},
            {"name": "random_equal_remove_layer14", "direction": "random_equal_norm", "layer": 14, "strength": -1.0},
            {"name": "primary_equal_add_layer14", "direction": "primary_minus_none", "layer": 14, "strength": 1.0},
        ]
    original_weights: dict[int, torch.Tensor] = {
        layer: model.model.layers[layer].mlp.down_proj.weight.detach().clone() for layer in args.layers
    }
    all_results = {}
    for variant in variants:
        variant_dir = args.out_dir / variant["name"]
        variant_dir.mkdir(parents=True, exist_ok=True)
        edit_meta = {
            "formula": "W_prime = W + strength * u @ (u.T @ W)",
            "variant": variant,
            "dtype": "bfloat16",
            "quantized": False,
        }
        if variant["direction"] is not None:
            layer = int(variant["layer"])
            target = model.model.layers[layer].mlp.down_proj.weight
            edited, actual_delta = apply_projection_edit(
                target, directions[variant["direction"]][layer], float(variant["strength"]),
                args.target_relative_frobenius,
            )
            target.data.copy_(edited)
            torch.save(actual_delta.detach().cpu(), variant_dir / "down_proj_delta.float32.pt")
            edit_meta.update(
                {
                    "tensor": f"model.layers.{layer}.mlp.down_proj.weight",
                    "base_sha256_float32": sha256_tensor(original_weights[layer]),
                    "edited_sha256_float32": sha256_tensor(target),
                    "direction_norm": float(directions[variant["direction"]][layer].norm().item()),
                    "actual_delta_frobenius": float(actual_delta.norm().item()),
                    "relative_frobenius_change": float(actual_delta.norm().item() / original_weights[layer].float().norm().item()),
                    "requested_relative_frobenius_change_pre_bf16": args.target_relative_frobenius,
                }
            )
        result = evaluate(model, tokenizer, items, skill_texts, args.eval_split, args.max_new_tokens)
        (variant_dir / "predictions.jsonl").write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in result["rows"]), encoding="utf-8"
        )
        (variant_dir / "summary.json").write_text(json.dumps(result["summary"], ensure_ascii=False, indent=2), encoding="utf-8")
        (variant_dir / "edit.json").write_text(json.dumps(edit_meta, ensure_ascii=False, indent=2), encoding="utf-8")
        all_results[variant["name"]] = {"summary": result["summary"], "edit": edit_meta}
        for layer, weight in original_weights.items():
            model.model.layers[layer].mlp.down_proj.weight.data.copy_(weight)
        torch.cuda.empty_cache()

    report = {
        "model": str(args.model),
        "pretrained_checkpoint": True,
        "quantized": False,
        "dtype": "torch.bfloat16",
        "eval_split": args.eval_split,
        "calibration_n": sum(item["split"] == "calibration" for item in items),
        "evaluation_n": sum(item["split"] == args.eval_split for item in items),
        "skill_excerpt_chars": args.skill_excerpt_chars,
        "layers": args.layers,
        "variants": all_results,
        "method_boundary": "Direct projection edit only; no gradient descent, no training, no quantization. A positive result would still require a fresh test split and behavior controls.",
    }
    (args.out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
