from __future__ import annotations

import json
import re
from pathlib import Path

import torch


def parse_answer(text: str) -> str | None:
    patterns = [
        r"(?:FINAL|ANSWER|OPTION)\s*[:：]\s*[*#\s]*([ABCD])\b",
        r"\*\*\s*([ABCD])\s*[.)]",
        r"(?:^|\n)\s*([ABCD])\s*[.)]",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).upper()
    return None


def cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(torch.nn.functional.cosine_similarity(a[None], b[None]).item())


def main() -> None:
    root = Path(__file__).resolve().parent / "experiments/eigenskill_real_skills/outputs"
    rows = [json.loads(line) for line in (root / "round45_process_stages.jsonl").read_text(encoding="utf-8").splitlines()]
    hidden = torch.load(root / "round45_process_stages.hidden.pt", map_location="cpu", weights_only=True)
    final = [r for r in rows if r["stage"] == 3]
    by_condition = {}
    for condition in ["format-control", "full", "wrong"]:
        rr = [r for r in final if r["condition"] == condition]
        pred = [parse_answer(r["answer"]) for r in rr]
        correct = sum(p == r["gold"] for p, r in zip(pred, rr) if p is not None)
        by_condition[condition] = {"n": len(rr), "parsed": sum(p is not None for p in pred), "correct": correct,
                                  "accuracy_on_parsed": correct / max(sum(p is not None for p in pred), 1),
                                  "predictions": {x: pred.count(x) for x in ["A", "B", "C", "D", None]}}
    similarity = {}
    for layer in ["6", "11", "17", "23"]:
        similarity[layer] = {}
        for stage in [1, 2, 3]:
            vals = []
            for task in sorted({r["task_id"] for r in rows}):
                key_fmt = f"{task}|format-control|stage{stage}"
                key_full = f"{task}|full|stage{stage}"
                key_wrong = f"{task}|wrong|stage{stage}"
                vals.append({"full_vs_format": cosine(hidden[key_full][layer], hidden[key_fmt][layer]),
                             "wrong_vs_format": cosine(hidden[key_wrong][layer], hidden[key_fmt][layer]),
                             "full_vs_wrong": cosine(hidden[key_full][layer], hidden[key_wrong][layer])})
            similarity[layer][str(stage)] = {k: sum(x[k] for x in vals) / len(vals) for k in vals[0]}
    out = {"rows": len(rows), "tasks": len({r["task_id"] for r in rows}), "by_condition": by_condition,
           "stage_hidden_cosine": similarity}
    (root / "round45_process_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
