from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills"
OUT = ROOT / "outputs"
TASKS = json.loads((OUT / "round40_all_tasks_four_positions.json").read_text(encoding="utf-8"))
PAIR_RELATION = {r["pair_id"]: r["relation"] for r in TASKS}
MODELS = {
    "Qwen3-0.6B": OUT / "round40_qwen3_06.jsonl",
    "Qwen2.5-1.5B": OUT / "round40_qwen25_15.jsonl",
    "Qwen3.5-0.8B": OUT / "round40_qwen35_08.jsonl",
}
CONDITIONS = ["none", "format-control", "full", "rules", "format-matched", "paraphrase", "wrong", "placebo"]
RELATIONS = ["relevant", "irrelevant", "relevant-dual", "conflicting"]


def load(path: Path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 3840, (path, len(rows))
    assert len({r["pair_id"] for r in rows}) == 120
    assert {r["position_variant"] for r in rows} == {"shift-0", "shift-1", "shift-2", "shift-3"}
    assert {r["condition"] for r in rows} == set(CONDITIONS)
    return rows


def bootstrap(values, seed, reps=4000):
    rng = random.Random(seed)
    n = len(values)
    draws = []
    for _ in range(reps):
        draws.append(sum(values[rng.randrange(n)] for _ in range(n)) / n)
    draws.sort()
    return [draws[100], draws[3900]]


def summarize(rows):
    by_pair = defaultdict(lambda: defaultdict(list))
    by_relation = {}
    for r in rows:
        by_pair[r["pair_id"]][r["condition"]].append(r)
        by_relation[r["pair_id"]] = PAIR_RELATION[r["pair_id"]]
    pair_acc = {p: {c: sum(int(x["correct"]) for x in by_pair[p][c]) / 4 for c in CONDITIONS} for p in by_pair}
    overall = {}
    for c in CONDITIONS:
        vals = [pair_acc[p][c] for p in pair_acc]
        overall[c] = sum(vals) / len(vals)
    relation_summary = {}
    deltas = {}
    for rel in RELATIONS:
        pairs = [p for p in pair_acc if by_relation[p] == rel]
        relation_summary[rel] = {}
        for c in CONDITIONS:
            vals = [pair_acc[p][c] for p in pairs]
            relation_summary[rel][c] = sum(vals) / len(vals)
        delta_values = [pair_acc[p]["full"] - pair_acc[p]["format-control"] for p in pairs]
        relation_summary[rel]["full_delta_vs_format"] = {
            "delta": sum(delta_values) / len(delta_values),
            "ci95": bootstrap(delta_values, 4000 + len(rel)),
            "pair_count": len(pairs),
        }
    # Position spread is computed directly from raw rows, but rows are still
    # grouped by the four position variants and not treated as independent.
    by_position = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_position[r["position_variant"]][r["condition"]].append(r)
    position_accuracy = {
        c: {v: sum(int(x["correct"]) for x in by_position[v][c]) / 120 for v in sorted(by_position)}
        for c in CONDITIONS
    }
    spreads = {c: max(x.values()) - min(x.values()) for c, x in position_accuracy.items()}
    overall_delta_values = [pair_acc[p]["full"] - pair_acc[p]["format-control"] for p in pair_acc]
    return {
        "row_count": len(rows),
        "pair_count": len(pair_acc),
        "overall": overall,
        "relations": relation_summary,
        "position_accuracy": position_accuracy,
        "position_spread": spreads,
        "overall_full_delta_vs_format": {
            "delta": sum(overall_delta_values) / len(overall_delta_values),
            "ci95": bootstrap(overall_delta_values, 4040),
        },
    }


result = {name: summarize(load(path)) for name, path in MODELS.items()}
(OUT / "round40_relation_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
for model, data in result.items():
    print(model)
    print("overall", json.dumps(data["overall"], ensure_ascii=False))
    print("full_delta", json.dumps(data["overall_full_delta_vs_format"], ensure_ascii=False))
    for rel in RELATIONS:
        x = data["relations"][rel]
        print(rel, "full_delta", json.dumps(x["full_delta_vs_format"], ensure_ascii=False), "full", round(x["full"], 4), "format", round(x["format-control"], 4))
    print("position_spread", json.dumps(data["position_spread"], ensure_ascii=False))
