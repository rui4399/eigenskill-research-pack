from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent / "experiments/eigenskill_real_skills/outputs"
    tasks = json.loads((root / "round48_independent_holdout_four_positions.json").read_text(encoding="utf-8"))
    relation = {t["pair_id"]: t["relation"] for t in tasks}
    rows = [json.loads(x) for x in (root / "round48_multitoken.jsonl").read_text(encoding="utf-8").splitlines()]
    base = {r["task_id"]: r for r in rows if r["intervention"] == "baseline_format"}
    out = {"rows": len(rows), "overall": {}, "by_relation": {}}
    for intervention in ["format_source_span", "full_source_span", "random_equal_norm_span"]:
        x = [r for r in rows if r["intervention"] == intervention]
        d = [r["margin"] - base[r["task_id"]]["margin"] for r in x]
        out["overall"][intervention] = {"mean_delta": sum(d) / len(d), "mean_abs_delta": sum(abs(v) for v in d) / len(d),
                                         "max_abs_delta": max(abs(v) for v in d), "positive": sum(v > 0 for v in d),
                                         "negative": sum(v < 0 for v in d)}
    for rel in ["relevant", "irrelevant", "conflicting"]:
        out["by_relation"][rel] = {}
        for intervention in ["format_source_span", "full_source_span", "random_equal_norm_span"]:
            x = [r for r in rows if relation[r["pair_id"]] == rel and r["intervention"] == intervention]
            d = [r["margin"] - base[r["task_id"]]["margin"] for r in x]
            out["by_relation"][rel][intervention] = {"n": len(d), "mean_delta": sum(d) / len(d),
                "mean_abs_delta": sum(abs(v) for v in d) / len(d), "positive": sum(v > 0 for v in d), "negative": sum(v < 0 for v in d)}
    (root / "round49_soft_margin_analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
