from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def read_ref(path: str, tokenizer: Any) -> str:
    ids = tokenizer(Path(path).read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:256]
    return tokenizer.decode(ids, skip_special_tokens=True)


def content(task: dict[str, Any], ref: str, previous: list[str], stage: int) -> str:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    instruction = {
        1: "List only observed facts and evidence.",
        2: "State the next diagnostic or verification action and the hypothesis it tests.",
        3: "Choose the best option. End with exactly FINAL: A, FINAL: B, FINAL: C, or FINAL: D.",
    }[stage]
    return (f"Use this reference as guidance:\n{ref}\n\nTask: {task['rewrite']}\nOptions:\n{options}\n\n"
            f"Previous stages:\n{chr(10).join(previous) if previous else '(none)'}\n\n"
            f"Stage {stage}: {instruction}\nAnswer briefly.")


def chat_text(tokenizer: Any, messages: list[dict[str, str]], generation: bool) -> str:
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=generation, enable_thinking=False)


def generate_answer(model: Any, tokenizer: Any, user_content: str, max_new: int) -> str:
    text = chat_text(tokenizer, [{"role": "user", "content": user_content}], True)
    batch = tokenizer(text, return_tensors="pt", add_special_tokens=False).to("cuda")
    with torch.inference_mode():
        generated = model.generate(**batch, do_sample=False, max_new_tokens=max_new, return_dict_in_generate=True)
    ids = generated.sequences[0, batch.input_ids.shape[1]:]
    return tokenizer.decode(ids, skip_special_tokens=True)


def answer_hidden(model: Any, tokenizer: Any, user_content: str, answer: str, layer: int, span: int) -> tuple[str, torch.Tensor]:
    prompt_text = chat_text(tokenizer, [{"role": "user", "content": user_content}], True)
    prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
    answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"]
    if not answer_ids:
        raise RuntimeError("assistant answer has no token ids")
    ids = prompt_ids + answer_ids
    input_ids = torch.tensor([ids], dtype=torch.long, device="cuda")
    attention = torch.ones_like(input_ids)
    pos = list(range(len(prompt_ids), len(ids)))[-min(span, len(answer_ids)):]
    with torch.inference_mode():
        out = model(input_ids=input_ids, attention_mask=attention, output_hidden_states=True, use_cache=False)
    return prompt_text + answer, out.hidden_states[layer][0, pos].float().detach()


def score_candidates(model: Any, tokenizer: Any, prefix_text: str, options: dict[str, str], layer_module: Any,
                     patch_positions: list[int], replacement: torch.Tensor | None, max_length: int) -> dict[str, float]:
    prefix_ids = tokenizer(prefix_text, add_special_tokens=False, truncation=True, max_length=max_length - 8)["input_ids"]
    candidates = [(k, tokenizer(" FINAL: " + k, add_special_tokens=False)["input_ids"]) for k in options]
    seqs = [prefix_ids + ids for _, ids in candidates]
    width = max(len(x) for x in seqs)
    ids_batch = torch.full((len(seqs), width), tokenizer.pad_token_id, dtype=torch.long, device="cuda")
    mask = torch.zeros_like(ids_batch)
    lengths = []
    for i, ids in enumerate(seqs):
        ids_batch[i, :len(ids)] = torch.tensor(ids, dtype=torch.long, device="cuda")
        mask[i, :len(ids)] = 1
        lengths.append(len(ids) - len(prefix_ids))

    def hook(_module: Any, _inputs: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        if replacement is not None:
            hidden = hidden.clone()
            for j, p in enumerate(patch_positions):
                if p < hidden.shape[1]:
                    hidden[:, p, :] = replacement[j].to(hidden.device, hidden.dtype)
        return (hidden, *output[1:]) if isinstance(output, tuple) else hidden

    handle = layer_module.register_forward_hook(hook)
    try:
        with torch.inference_mode():
            logits = model(input_ids=ids_batch, attention_mask=mask, use_cache=False).logits.float()
            log_probs = torch.log_softmax(logits, dim=-1)
    finally:
        handle.remove()
    scores: dict[str, float] = {}
    for i, (label, _) in enumerate(candidates):
        n = lengths[i]
        pred = log_probs[i, len(prefix_ids) - 1:len(prefix_ids) - 1 + n]
        target = ids_batch[i, len(prefix_ids):len(prefix_ids) + n]
        scores[label] = float(pred.gather(1, target[:, None]).squeeze(1).mean().item())
    return scores


def choose(scores: dict[str, float]) -> str:
    return max(scores, key=scores.get)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--tasks", required=True)
    ap.add_argument("--full-skill", required=True); ap.add_argument("--wrong-skill", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--layer", type=int, default=11); ap.add_argument("--span", type=int, default=8)
    ap.add_argument("--max-new-tokens", type=int, default=48); ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--all-positions", action="store_true")
    args = ap.parse_args()
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16, device_map={"": "cuda:0"}, local_files_only=True, attn_implementation="sdpa").eval()
    tasks_all = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    selected = [t for t in tasks_all if t.get("relation") == "relevant" and (args.all_positions or t.get("position_variant") == "shift-0")]
    tasks = selected[:args.limit]
    refs = {"format-control": "(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)", "full": read_ref(args.full_skill, tokenizer), "wrong": read_ref(args.wrong_skill, tokenizer)}
    rows: list[dict[str, Any]] = []
    for task in tasks:
        generated: dict[str, tuple[str, str, str]] = {}
        for condition, ref in refs.items():
            s1 = generate_answer(model, tokenizer, content(task, ref, [], 1), args.max_new_tokens)
            s2 = generate_answer(model, tokenizer, content(task, ref, ["Stage 1: " + s1], 2), args.max_new_tokens)
            generated[condition] = (s1, s2, ref)
        format_s1, format_s2, format_ref = generated["format-control"]
        full_s1, full_s2, _ = generated["full"]
        format_stage3 = content(task, format_ref, ["Stage 1: " + format_s1, "Stage 2: " + format_s2], 3)
        format_stage3_text = chat_text(tokenizer, [{"role": "user", "content": format_stage3}], True)
        # Locate the final span of the format Stage 2 answer in the Stage 3 formatted prefix.
        answer_start = format_stage3_text.rfind(format_s2)
        if answer_start < 0:
            raise RuntimeError("format Stage 2 answer not found in Stage 3 prompt")
        answer_end = answer_start + len(format_s2)
        enc = tokenizer(format_stage3_text, return_offsets_mapping=True, add_special_tokens=False)
        target_candidates = [i for i, (s, e) in enumerate(enc["offset_mapping"]) if e > s and s < answer_end and e > answer_start]
        if not target_candidates:
            raise RuntimeError("format Stage 2 target span has no token positions")
        actual_span = min(args.span, len(target_candidates))
        target_pos = target_candidates[-actual_span:]
        full_stage2_text, source = answer_hidden(model, tokenizer, content(task, generated["full"][2], ["Stage 1: " + full_s1], 2), full_s2, args.layer, actual_span)
        target_text, target = answer_hidden(model, tokenizer, content(task, format_ref, ["Stage 1: " + format_s1], 2), format_s2, args.layer, actual_span)
        delta = source - target
        random_delta = torch.randn_like(delta); random_delta = random_delta / random_delta.norm(dim=1, keepdim=True) * delta.norm(dim=1, keepdim=True).clamp_min(1e-8)
        replacements = {"baseline_format": None, "full_stage2_source": source, "random_equal_norm": target + random_delta}
        for intervention, replacement in replacements.items():
            scores = score_candidates(model, tokenizer, format_stage3_text, task["options"], model.model.layers[args.layer - 1], target_pos, replacement, args.max_length)
            prediction = choose(scores)
            rows.append({"task_id": task["id"], "pair_id": task["pair_id"], "gold": task["gold"], "intervention": intervention, "prediction": prediction, "correct": prediction == task["gold"], "margin": sorted(scores.values(), reverse=True)[0] - sorted(scores.values(), reverse=True)[1], "scores": scores, "stage2_full": full_s2, "stage2_format": format_s2, "span": actual_span, "requested_span": args.span, "layer": args.layer})
        del source, target, delta, random_delta
        torch.cuda.empty_cache()
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    out.with_suffix(".meta.json").write_text(json.dumps({"model": args.model, "tasks": len(tasks), "rows": len(rows), "layer": args.layer, "span": args.span, "dtype": "torch.bfloat16", "quantized": False, "intervention": "stage2_answer_span_into_stage3_format"}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tasks": len(tasks), "rows": len(rows), "layer": args.layer, "span": args.span}, ensure_ascii=False))


if __name__ == "__main__": main()
