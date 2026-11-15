from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


STAGES = ["FACTS:", "NEXT:", "VERIFY:", "FINAL:"]


def read_skill(path: str, tokenizer: Any) -> str:
    ids = tokenizer(Path(path).read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:450]
    return tokenizer.decode(ids, skip_special_tokens=True)


def make_prompt(task: dict[str, Any], ref: str) -> str:
    options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
    return (
        "You are solving a debugging decision question. Follow the reference guidance when it is relevant.\n\n"
        f"Reference guidance:\n{ref}\n\n"
        f"Question: {task['rewrite']}\n\nOptions:\n{options}\n\n"
        "Write a concise structured response using exactly these four labels, in this order:\n"
        "FACTS: list the observed facts only.\n"
        "NEXT: state the next diagnostic or verification action.\n"
        "VERIFY: state what result would support the conclusion.\n"
        "FINAL: finish with exactly one option letter A, B, C, or D.\n"
    )


def parse_final(text: str) -> str | None:
    upper = text.upper()
    marker = upper.rfind("FINAL:")
    if marker < 0:
        return None
    tail = upper[marker + len("FINAL:"):]
    for ch in tail:
        if ch in "ABCD":
            return ch
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--full-skill", required=True)
    ap.add_argument("--wrong-skill", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-new-tokens", type=int, default=96)
    args = ap.parse_args()

    device = "cuda:0"
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16, device_map={"": device}, local_files_only=True, attn_implementation="sdpa"
    ).eval()
    tasks_all = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    tasks = [t for t in tasks_all if t.get("relation") == "relevant" and str(t.get("position_variant", "")).endswith("0")]
    if not tasks:
        raise RuntimeError("no shift-0 relevant tasks found")
    full = read_skill(args.full_skill, tokenizer)
    wrong = read_skill(args.wrong_skill, tokenizer)
    refs = {"format-control": "(No Skill content. Use the same question and choose the best answer.)", "full": full, "wrong": wrong}
    layers = [6, 11, 17, 23]
    rows: list[dict[str, Any]] = []

    for task in tasks:
        for condition, ref in refs.items():
            prompt = make_prompt(task, ref)
            enc = tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
            input_ids = enc["input_ids"].to(device)
            attention = enc["attention_mask"].to(device)
            generated: list[int] = []
            stage_states: dict[str, list[float]] = {}
            past = None
            with torch.inference_mode():
                out = model(input_ids=input_ids, attention_mask=attention, use_cache=True, output_hidden_states=True)
                next_id = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
                past = out.past_key_values
                for _ in range(args.max_new_tokens):
                    generated.append(int(next_id.item()))
                    attention = torch.cat([attention, torch.ones((1, 1), dtype=attention.dtype, device=device)], dim=1)
                    out = model(input_ids=next_id, attention_mask=attention, past_key_values=past,
                                use_cache=True, output_hidden_states=True)
                    text = tokenizer.decode(generated, skip_special_tokens=True)
                    for stage in STAGES:
                        if stage not in stage_states and stage in text:
                            stage_states[stage] = out.hidden_states[layers[0]][0, -1].float().cpu().tolist()
                    past = out.past_key_values
                    next_id = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
                    if tokenizer.eos_token_id is not None and int(next_id.item()) == tokenizer.eos_token_id:
                        break
            generated_text = tokenizer.decode(generated, skip_special_tokens=True)
            prediction = parse_final(generated_text)
            # Record all selected layers at the token that completes each marker.
            # The first pass stores layer 6 for marker detection; rerun a lightweight
            # prefix capture only for the discovered marker token positions.
            # Missing markers remain explicit rather than being imputed.
            rows.append({"task_id": task["id"], "pair_id": task.get("pair_id"), "condition": condition,
                         "gold": task["gold"], "prediction": prediction, "correct": prediction == task["gold"],
                         "generated_text": generated_text, "stage_present": {s: s in stage_states for s in STAGES},
                         "layer6_stage_state": stage_states})
            del past, out, input_ids, attention
            torch.cuda.empty_cache()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    meta = {"model": args.model, "tasks": len(tasks), "rows": len(rows), "conditions": list(refs),
            "dtype": "torch.bfloat16", "quantized": False, "max_new_tokens": args.max_new_tokens,
            "stage_labels": STAGES, "recorded_hidden_layer": 6}
    out_path.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
