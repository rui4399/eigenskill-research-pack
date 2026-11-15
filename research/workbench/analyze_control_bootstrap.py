from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path


def load(path):
    groups = defaultdict(dict)
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            groups[(r["relation"], r["pair_id"])][r["condition"]] = groups[(r["relation"], r["pair_id"])].get(r["condition"], []) + [float(r["correct"])]
    return groups


def q(xs, p):
    ys = sorted(xs)
    return ys[int(p * (len(ys) - 1))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bootstrap", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=20261108)
    args = ap.parse_args()
    random.seed(args.seed)
    out = {"bootstrap": args.bootstrap, "seed": args.seed, "models": {}}
    for spec in args.input:
        model, path = spec.split("=", 1)
        groups = load(path)
        by_rel = defaultdict(list)
        for (rel, pair), conds in groups.items():
            if "format-control" not in conds:
                continue
            base = sum(conds["format-control"]) / len(conds["format-control"])
            for c in ("full", "length-control", "structure-control", "rules-only", "wrong"):
                if c in conds:
                    by_rel[(rel, c)].append(sum(conds[c]) / len(conds[c]) - base)
        result = {}
        for (rel, c), vals in sorted(by_rel.items()):
            boots = [sum(random.choice(vals) for _ in vals) / len(vals) for _ in range(args.bootstrap)]
            result[f"{rel}|{c}"] = {"estimate": sum(vals) / len(vals), "ci95": [q(boots, .025), q(boots, .975)], "n_pairs": len(vals)}
        out["models"][model] = result
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
