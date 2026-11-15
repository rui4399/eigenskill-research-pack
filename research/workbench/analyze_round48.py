from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent / "experiments/eigenskill_real_skills/outputs"
    tasks = json.loads((root / "round48_independent_holdout_four_positions.json").read_text(encoding="utf-8"))
    relation = {t["pair_id"]: t["relation"] for t in tasks}
    rows = [json.loads(x) for x in (root / "round48_multitoken.jsonl").read_text(encoding="utf-8").splitlines()]
    for r in rows:
        r["relation"] = relation[r["pair_id"]]
    base = {r["task_id"]: r for r in rows if r["intervention"] == "baseline_format"}
    out = {"rows": len(rows), "pairs": len(relation), "by_relation": {}, "changed": []}
    for rel in ["relevant", "irrelevant", "conflicting"]:
        group = [r for r in rows if r["relation"] == rel]
        info = {}
        for intervention in ["baseline_format", "format_source_span", "full_source_span", "random_equal_norm_span"]:
            x = [r for r in group if r["intervention"] == intervention]
            info[intervention] = {"n": len(x), "accuracy": sum(r["correct"] for r in x) / len(x),
                                  "mean_margin": sum(r["margin"] for r in x) / len(x)}
        x = [r for r in group if r["intervention"] == "full_source_span"]
        changed = [r for r in x if r["prediction"] != base[r["task_id"]]["prediction"]]
        info["full_changes"] = {"changed": len(changed),
                                 "fixed": sum(r["correct"] and not base[r["task_id"]]["correct"] for r in changed),
                                 "regressed": sum(not r["correct"] and base[r["task_id"]]["correct"] for r in changed),
                                 "pairs": sorted({r["pair_id"] for r in changed})}
        out["by_relation"][rel] = info
        out["changed"].extend([{k: r[k] for k in ["task_id", "pair_id", "relation", "position_variant", "prediction", "correct"]} for r in changed])
    (root / "round48_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
