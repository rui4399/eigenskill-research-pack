from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def read_skill(path: str, tokenizer: Any) -> str:
    ids = tokenizer(Path(path).read_text(encoding="utf-8"), add_special_tokens=False).input_ids[:256]
    return tokenizer.decode(ids, skip_special_tokens=True)


def run_stage(model: Any, tokenizer: Any, prompt: str, layers: list[int], max_new: int):
    messages = [{"role": "user", "content": prompt}]
    batch = tokenizer.apply_chat_template(
        messages, return_tensors="pt", add_generation_prompt=True, return_dict=True, enable_thinking=False
    ).to("cuda")
    with torch.inference_mode():
        generated = model.generate(**batch, do_sample=False, max_new_tokens=max_new, return_dict_in_generate=True)
        new_ids = generated.sequences[0, batch.input_ids.shape[1]:]
        answer = tokenizer.decode(new_ids, skip_special_tokens=True)
        full = tokenizer.apply_chat_template(
            messages + [{"role": "assistant", "content": answer}], tokenize=True, return_tensors="pt"
        ).to("cuda")
        output = model(**full, output_hidden_states=True, use_cache=False)
        hidden = {str(layer): output.hidden_states[layer][0, -1].float().cpu() for layer in layers}
    return answer, hidden


def parse_letter(text: str) -> str | None:
    upper = text.upper()
    for marker in ("FINAL:", "ANSWER:", "OPTION:"):
        if marker in upper:
            tail = upper.rsplit(marker, 1)[1]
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
    ap.add_argument("--relations", default="relevant,irrelevant")
    ap.add_argument("--max-new-tokens", type=int, default=48)
    args = ap.parse_args()
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, dtype=torch.bfloat16, device_map={"": "cuda:0"}, local_files_only=True, attn_implementation="sdpa"
    ).eval()
    wanted = set(args.relations.split(","))
    tasks_all = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    tasks = [t for t in tasks_all if t.get("relation") in wanted and str(t.get("position_variant", "")).endswith("0")]
    full = read_skill(args.full_skill, tokenizer)
    wrong = read_skill(args.wrong_skill, tokenizer)
    refs = {"format-control": "(No skill content. Follow the requested stages, but infer no domain-specific workflow from a reference.)",
            "full": full, "wrong": wrong}
    layers = [6, 11, 17, 23]
    stages = [
        "List only the observed facts and evidence. Do not infer a cause.",
        "State the next diagnostic or verification action and the hypothesis it tests.",
        "State what result would support the conclusion, what remains unverified, and end with FINAL: A, B, C, or D.",
    ]
    rows: list[dict[str, Any]] = []
    hidden: dict[str, dict[str, torch.Tensor]] = {}
    for task in tasks:
        options = "\n".join(f"{k}. {v}" for k, v in task["options"].items())
        for condition, ref in refs.items():
            transcript: list[str] = []
            for stage_idx, instruction in enumerate(stages, 1):
                prompt = (
                    f"Use this reference as guidance:\n{ref}\n\n"
                    f"Task: {task['rewrite']}\nOptions:\n{options}\n\n"
                    f"Previous stages:\n{chr(10).join(transcript) if transcript else '(none)'}\n\n"
                    f"Stage {stage_idx}: {instruction}\nAnswer briefly with evidence."
                )
                answer, h = run_stage(model, tokenizer, prompt, layers, args.max_new_tokens)
                transcript.append(f"Stage {stage_idx}: {answer}")
                key = f"{task['id']}|{condition}|stage{stage_idx}"
                hidden[key] = h
                pred = parse_letter(answer) if stage_idx == 3 else None
                rows.append({"task_id": task["id"], "pair_id": task.get("pair_id"), "relation": task.get("relation"),
                             "condition": condition, "stage": stage_idx, "answer": answer, "prediction": pred,
                             "gold": task["gold"], "correct": pred == task["gold"] if stage_idx == 3 else None})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    torch.save(hidden, out.with_suffix(".hidden.pt"))
    meta = {"model": args.model, "tasks": len(tasks), "rows": len(rows), "conditions": list(refs),
            "relations": sorted(wanted), "stages": [1, 2, 3], "layers": layers, "dtype": "torch.bfloat16", "quantized": False,
            "max_new_tokens": args.max_new_tokens,
            "skill_sha256": {k: hashlib.sha256(v.encode()).hexdigest() for k, v in (("full", full), ("wrong", wrong))}}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
