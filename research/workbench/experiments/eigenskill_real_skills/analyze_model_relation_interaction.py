"""Task-cluster bootstrap for model x task-relation interactions in R40.

The unit of resampling is the original pair_id. Four position variants are
averaged inside each pair before the model/relation cell is formed.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path


def load(path: Path, model: str):
    groups = defaultdict(lambda: defaultdict(list))
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row.get("condition") not in {"format-control", "full"}:
                continue
            raw_scenario = row.get("scenario", row.get("relation"))
            scenario = {
                "applicable": "relevant",
                "inapplicable": "irrelevant",
                "conflict": "conflicting",
                "relevant": "relevant",
                "irrelevant": "irrelevant",
                "conflicting": "conflicting",
            }.get(raw_scenario)
            pair = row.get("pair_id")
            if scenario not in {"relevant", "irrelevant", "conflicting"} or not pair:
                continue
            groups[(scenario, pair)][row["condition"]].append(1.0 if row["correct"] else 0.0)
    cells = {}
    for (scenario, pair), conds in groups.items():
        if not {"format-control", "full"} <= set(conds):
            continue
        f = sum(conds["format-control"]) / len(conds["format-control"])
        full = sum(conds["full"]) / len(conds["full"])
        cells[(scenario, pair)] = {"format": f, "full": full, "delta": full - f}
    return model, cells


def cell_means(data, sample=None):
    out = {}
    for model, cells in data.items():
        for scenario in ("relevant", "irrelevant", "conflicting"):
            pairs = [p for (s, p) in cells if s == scenario]
            if sample is None:
                chosen = pairs
            else:
                chosen = [random.choice(pairs) for _ in pairs]
            ds = [cells[(scenario, p)]["delta"] for p in chosen]
            out[(model, scenario)] = sum(ds) / len(ds) if ds else None
    return out


def residuals(means):
    models = sorted({m for m, _ in means})
    scenarios = ["relevant", "irrelevant", "conflicting"]
    grand = sum(means.values()) / len(means)
    mm = {m: sum(means[(m, s)] for s in scenarios) / len(scenarios) for m in models}
    sm = {s: sum(means[(m, s)] for m in models) / len(models) for s in scenarios}
    return {f"{m}|{s}": means[(m, s)] - mm[m] - sm[s] + grand for m in models for s in scenarios}, grand


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", nargs=3, required=True, help="model=path pairs")
    ap.add_argument("--out", required=True)
    ap.add_argument("--bootstrap", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261108)
    args = ap.parse_args()
    random.seed(args.seed)
    data = {}
    pair_counts = {}
    for spec in args.input:
        model, raw = spec.split("=", 1)
        _, cells = load(Path(raw), model)
        data[model] = cells
        pair_counts[model] = {s: len({p for (ss, p) in cells if ss == s}) for s in ("relevant", "irrelevant", "conflicting")}
    means = cell_means(data)
    res, grand = residuals(means)
    boot = defaultdict(list)
    for _ in range(args.bootstrap):
        bm = cell_means(data, sample=True)
        br, _ = residuals(bm)
        for k, v in br.items():
            boot[k].append(v)
    def pct(xs, q):
        xs = sorted(xs)
        return xs[min(len(xs) - 1, max(0, int(q * (len(xs) - 1))))]
    result = {
        "source": "R40 four-position relation replication",
        "models": sorted(data),
        "pair_counts": pair_counts,
        "cell_delta_full_minus_format": {f"{m}|{s}": means[(m, s)] for m, s in means},
        "grand_mean": grand,
        "interaction_residuals": {},
        "bootstrap": {"replicates": args.bootstrap, "seed": args.seed, "unit": "pair_id"},
    }
    for k, v in res.items():
        xs = boot[k]
        result["interaction_residuals"][k] = {
            "estimate": v,
            "ci95": [pct(xs, 0.025), pct(xs, 0.975)],
            "p_abs_ge_zero": sum(abs(x) >= abs(v) for x in xs) / len(xs),
        }
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
