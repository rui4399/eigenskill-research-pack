from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills"
OUT = ROOT / "outputs"
MODELS = {
    "Qwen3-0.6B": OUT / "round39_qwen3_06.jsonl",
    "Qwen2.5-1.5B": OUT / "round39_qwen25_15.jsonl",
    "Qwen3.5-0.8B": OUT / "round39_qwen35_08.jsonl",
}
CONDITIONS = ["none", "format-control", "full", "rules", "format-matched", "paraphrase", "wrong", "placebo"]
SEED = 3908


def load(path: Path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 1056, (path, len(rows))
    assert len({r["pair_id"] for r in rows}) == 33
    assert {r["position_variant"] for r in rows} == {"shift-0", "shift-1", "shift-2", "shift-3"}
    assert {r["condition"] for r in rows} == set(CONDITIONS)
    return rows


def summarize(rows):
    # First average the four position copies within pair x condition.
    by_pair = defaultdict(lambda: defaultdict(list))
    by_pos = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_pair[r["pair_id"]][r["condition"]].append(r)
        by_pos[r["position_variant"]][r["condition"]].append(r)
    pair_acc = {p: {c: sum(x["correct"] for x in by_pair[p][c]) / 4 for c in CONDITIONS} for p in by_pair}
    pair_margin = {p: {c: sum(x["margin"] for x in by_pair[p][c]) / 4 for c in CONDITIONS} for p in by_pair}
    condition = {}
    for c in CONDITIONS:
        vals = [pair_acc[p][c] for p in pair_acc]
        margins = [pair_margin[p][c] for p in pair_margin]
        positions = {v: sum(x["correct"] for x in by_pos[v][c]) / 33 for v in sorted(by_pos)}
        condition[c] = {
            "accuracy": sum(vals) / len(vals),
            "mean_margin": sum(margins) / len(margins),
            "position_accuracy": positions,
            "position_spread": max(positions.values()) - min(positions.values()),
        }
    rng = random.Random(SEED)
    deltas = {}
    pairs = list(pair_acc)
    for c in CONDITIONS:
        if c == "format-control":
            continue
        observed = sum(pair_acc[p][c] - pair_acc[p]["format-control"] for p in pairs) / len(pairs)
        boots = []
        for _ in range(4000):
            sample = [rng.choice(pairs) for _ in pairs]
            boots.append(sum(pair_acc[p][c] - pair_acc[p]["format-control"] for p in sample) / len(sample))
        boots.sort()
        deltas[c] = {"delta": observed, "ci95": [boots[100], boots[3900]]}
    return {"condition": condition, "deltas_vs_format": deltas, "pair_count": len(pairs), "row_count": len(rows)}


result = {name: summarize(load(path)) for name, path in MODELS.items()}
(OUT / "round39_four_position_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
for name, data in result.items():
    print(name)
    for c in CONDITIONS:
        x = data["condition"][c]
        print(f"  {c:16s} acc={x['accuracy']:.3f} margin={x['mean_margin']:.3f} spread={x['position_spread']:.3f}")
    print("  deltas", json.dumps(data["deltas_vs_format"], ensure_ascii=False))
