from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills"
OUT = ROOT / "outputs"
TASKS = json.loads((OUT / "round41_independent_holdout_four_positions.json").read_text(encoding="utf-8"))
PAIR_RELATION = {r["pair_id"]: r["relation"] for r in TASKS}
MODELS = {
    "Qwen3-0.6B": OUT / "round41_qwen3_06.jsonl",
    "Qwen2.5-1.5B": OUT / "round41_qwen25_15.jsonl",
    "Qwen3.5-0.8B": OUT / "round41_qwen35_08.jsonl",
}
CONDITIONS = ["format-control", "full", "rules", "wrong"]
RELATIONS = ["relevant", "irrelevant", "conflicting"]


def ci(values, seed, reps=4000):
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return [draws[100], draws[3900]]


def summarize(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 768, (path, len(rows))
    assert len({r["pair_id"] for r in rows}) == 48
    by_pair = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_pair[row["pair_id"]][row["condition"]].append(row)
    pair_acc = {p: {c: sum(int(r["correct"]) for r in by_pair[p][c]) / 4 for c in CONDITIONS} for p in by_pair}
    overall = {c: sum(pair_acc[p][c] for p in pair_acc) / len(pair_acc) for c in CONDITIONS}
    relation_stats = {}
    for rel in RELATIONS:
        pairs = [p for p in pair_acc if PAIR_RELATION[p] == rel]
        delta = [pair_acc[p]["full"] - pair_acc[p]["format-control"] for p in pairs]
        relation_stats[rel] = {
            "pair_count": len(pairs),
            "accuracy": {c: sum(pair_acc[p][c] for p in pairs) / len(pairs) for c in CONDITIONS},
            "full_delta_vs_format": {"delta": sum(delta) / len(delta), "ci95": ci(delta, 4100 + len(rel))},
        }
    overall_delta = [pair_acc[p]["full"] - pair_acc[p]["format-control"] for p in pair_acc]
    by_pos = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_pos[row["position_variant"]][row["condition"]].append(row)
    position_accuracy = {c: {v: sum(int(r["correct"]) for r in by_pos[v][c]) / 48 for v in sorted(by_pos)} for c in CONDITIONS}
    return {
        "row_count": len(rows),
        "pair_count": len(pair_acc),
        "overall": overall,
        "overall_full_delta_vs_format": {"delta": sum(overall_delta) / len(overall_delta), "ci95": ci(overall_delta, 4141)},
        "relations": relation_stats,
        "position_accuracy": position_accuracy,
        "position_spread": {c: max(v.values()) - min(v.values()) for c, v in position_accuracy.items()},
    }


result = {name: summarize(path) for name, path in MODELS.items()}
(OUT / "round41_holdout_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
for model, data in result.items():
    print(model, "overall", json.dumps(data["overall"], ensure_ascii=False))
    print("overall full delta", json.dumps(data["overall_full_delta_vs_format"], ensure_ascii=False))
    for rel in RELATIONS:
        print(rel, json.dumps(data["relations"][rel]["full_delta_vs_format"], ensure_ascii=False))
    print("position spread", json.dumps(data["position_spread"], ensure_ascii=False))
