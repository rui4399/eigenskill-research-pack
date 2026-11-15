from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import skill_interaction_probe as base

FORMAT_REF = "(No Skill content. Use the same question and choose the best answer.)"


def read_ref(path: str, tokenizer: Any) -> str:
    ids = tokenizer(Path(path).read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:450]
    return tokenizer.decode(ids, skip_special_tokens=True)


def make_prefix(task: dict[str, Any], ref: str) -> tuple[str, int, int]:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    text = "Choose exactly one best option.\n\nReference guidance:\n" + ref + "\n\nQuestion: " + task["rewrite"] + "\n\nOptions:\n"
    q0 = text.index(task["rewrite"])
    return text, q0, q0 + len(task["rewrite"])


def question_positions(tokenizer: Any, text: str, q0: int, q1: int, span: int) -> list[int]:
    enc = tokenizer(text, add_special_tokens=False, return_offsets_mapping=True)
    pos = [i for i, (s, e) in enumerate(enc["offset_mapping"]) if e > s and s >= q0 and e <= q1]
    return pos[-span:]


def capture_span(model: Any, tokenizer: Any, prefix: str, q0: int, q1: int, layer: int, device: str, span: int) -> torch.Tensor:
    enc = tokenizer(prefix, return_tensors="pt", add_special_tokens=False, return_offsets_mapping=True)
    offsets = enc.pop("offset_mapping")[0].tolist()
    pos = [i for i, (s, e) in enumerate(offsets) if e > s and s >= q0 and e <= q1][-span:]
    batch = {k: v.to(device) for k, v in enc.items()}
    with torch.inference_mode():
        out = model(**batch, output_hidden_states=True, use_cache=False)
    return out.hidden_states[layer][0, pos].float().detach()


def score(model: Any, tokenizer: Any, prefix: str, options: dict[str, str], module: Any,
          positions: list[int], replacement: torch.Tensor | None, device: str, max_length: int) -> dict[str, float]:
    prefix_ids = tokenizer(prefix, add_special_tokens=False, truncation=True, max_length=max_length - 1)["input_ids"]
    examples = [(k, tokenizer(" " + v, add_special_tokens=False)["input_ids"]) for k, v in options.items()]
    batches = [prefix_ids + ids[: max(1, max_length - len(prefix_ids))] for _, ids in examples]
    width = max(len(x) for x in batches)
    ids_batch = torch.full((len(batches), width), tokenizer.pad_token_id, dtype=torch.long, device=device)
    mask = torch.zeros_like(ids_batch)
    lengths = []
    for i, ids in enumerate(batches):
        ids_batch[i, :len(ids)] = torch.tensor(ids, dtype=torch.long, device=device)
        mask[i, :len(ids)] = 1
        lengths.append(len(ids) - len(prefix_ids))

    def hook(_module: Any, _inputs: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        hidden = hidden.clone()
        if replacement is not None:
            for j, p in enumerate(positions):
                if p < hidden.shape[1]:
                    hidden[:, p, :] = replacement[j].to(hidden.device, hidden.dtype)
        return (hidden, *output[1:]) if isinstance(output, tuple) else hidden

    handle = module.register_forward_hook(hook)
    try:
        with torch.inference_mode():
            logits = model(input_ids=ids_batch, attention_mask=mask, use_cache=False).logits.float()
            log_probs = torch.log_softmax(logits, dim=-1)
    finally:
        handle.remove()
    scores: dict[str, float] = {}
    for i, (label, _) in enumerate(examples):
        n = lengths[i]
        pred = log_probs[i, len(prefix_ids) - 1: len(prefix_ids) - 1 + n]
        target = ids_batch[i, len(prefix_ids): len(prefix_ids) + n]
        scores[label] = float(pred.gather(1, target[:, None]).squeeze(1).mean().item())
    return scores


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--layer", type=int, default=11)
    ap.add_argument("--span", type=int, default=8)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--all-tasks", action="store_true")
    args = ap.parse_args()
    device = "cuda:0"
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16, device_map={"": device}, local_files_only=True, attn_implementation="sdpa").eval()
    tasks_all = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    tasks = tasks_all if args.all_tasks else [t for t in tasks_all if t.get("relation") == "relevant"]
    skill = read_ref(args.skill, tokenizer)
    rows: list[dict[str, Any]] = []
    for task in tasks:
        full, fq0, fq1 = make_prefix(task, skill)
        fmt, tq0, tq1 = make_prefix(task, FORMAT_REF)
        target_pos = question_positions(tokenizer, fmt, tq0, tq1, args.span)
        source = capture_span(model, tokenizer, full, fq0, fq1, args.layer, device, args.span)
        target = capture_span(model, tokenizer, fmt, tq0, tq1, args.layer, device, args.span)
        delta = source - target
        rand = torch.randn_like(delta)
        rand = rand / rand.norm(dim=1, keepdim=True) * delta.norm(dim=1, keepdim=True).clamp_min(1e-8)
        replacements = {"baseline_format": None, "full_source_span": source, "random_equal_norm_span": target + rand, "format_source_span": target}
        for name, replacement in replacements.items():
            scores = score(model, tokenizer, fmt, task["options"], model.model.layers[args.layer - 1], target_pos, replacement, device, args.max_length)
            dec = base.decision_from_scores(scores, task["gold"])
            rows.append({"task_id": task["id"], "pair_id": task.get("pair_id"), "position_variant": task.get("position_variant"), "layer": args.layer, "span": args.span, "intervention": name, "prediction": dec["prediction"], "correct": bool(dec["correct"]), "margin": float(dec["margin"]), "scores": scores, "delta_norm": float(delta.norm().item())})
        del source, target, delta, rand
        torch.cuda.empty_cache()
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({"model": args.model, "tasks": len(tasks), "rows": len(rows), "layer": args.layer, "span": args.span, "dtype": "torch.bfloat16", "quantized": False, "patch_position": "last_question_tokens", "source": "full", "target": "format-control", "task_selection": "all" if args.all_tasks else "relevant"}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tasks": len(tasks), "rows": len(rows), "layer": args.layer, "span": args.span}, ensure_ascii=False))


if __name__ == "__main__":
    main()
