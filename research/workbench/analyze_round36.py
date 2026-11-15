from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "experiments" / "eigenskill_real_skills" / "outputs"
MODELS = {
    "Qwen3-0.6B": OUT / "round36_qwen3_06.jsonl",
    "Qwen2.5-1.5B": OUT / "round36_qwen25_15.jsonl",
    "Qwen3.5-0.8B": OUT / "round36_qwen35_08.jsonl",
}
CONDS = ["none", "format-control", "correct", "wrong", "irrelevant"]


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def load(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 600, (path, len(rows))
    assert {r["condition"] for r in rows} == set(CONDS)
    return rows


def acc(rows):
    return mean([int(r["correct"]) for r in rows])


def metric(rows):
    by = {c: [r for r in rows if r["condition"] == c] for c in CONDS}
    return {
        "n_per_condition": len(by["none"]),
        "accuracy": {c: acc(by[c]) for c in CONDS},
        "G_correct_minus_format": acc(by["correct"]) - acc(by["format-control"]),
        "R_correct_minus_wrong": acc(by["correct"]) - acc(by["wrong"]),
        "U_irrelevant_minus_format": acc(by["irrelevant"]) - acc(by["format-control"]),
    }


def bootstrap_cluster(rows, field, value_a, value_b, reps=4000, seed=36):
    rng = random.Random(seed)
    groups = sorted({(r["scenario"], r["group"]) for r in rows})
    clusters = {
        g: [r for r in rows if (r["scenario"], r["group"]) == g]
        for g in groups
    }
    diffs = []
    for _ in range(reps):
        sampled = [rng.choice(groups) for _ in groups]
        selected = [r for g in sampled for r in clusters[g]]
        a = [r for r in selected if r["condition"] == value_a]
        b = [r for r in selected if r["condition"] == value_b]
        diffs.append(acc(a) - acc(b))
    diffs.sort()
    return {
        "estimate": mean([r["correct"] for r in rows if r["condition"] == value_a])
        - mean([r["correct"] for r in rows if r["condition"] == value_b]),
        "ci95": [diffs[int(reps * 0.025)], diffs[int(reps * 0.975) - 1]],
        "clusters": len(groups),
        "reps": reps,
    }


def main():
    payload = {"experiment": "round36_externalized_skill_relation_analysis", "models": {}}
    for model, path in MODELS.items():
        rows = load(path)
        entry = {"overall": metric(rows), "by_scenario": {}, "by_skill_a": {}, "by_split": {}}
        for scenario in sorted({r["scenario"] for r in rows}):
            subset = [r for r in rows if r["scenario"] == scenario]
            entry["by_scenario"][scenario] = metric(subset)
        for skill in sorted({r["skill_a"] for r in rows}):
            subset = [r for r in rows if r["skill_a"] == skill]
            entry["by_skill_a"][skill] = metric(subset)
        for split in ("calibration", "validation", "test"):
            entry["by_split"][split] = metric([r for r in rows if r["split"] == split])
        entry["bootstrap_overall"] = {
            "G": bootstrap_cluster(rows, "condition", "correct", "format-control"),
            "R": bootstrap_cluster(rows, "condition", "correct", "wrong"),
            "U": bootstrap_cluster(rows, "condition", "irrelevant", "format-control"),
        }
        payload["models"][model] = entry
    (OUT / "round36_externalized_analysis.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
