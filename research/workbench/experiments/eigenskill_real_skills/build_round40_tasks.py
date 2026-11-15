from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
source = json.loads((ROOT / "outputs" / "round36_externalized_tasks.json").read_text(encoding="utf-8"))
labels = ["A", "B", "C", "D"]
relation = {
    "applicable": "relevant",
    "inapplicable": "irrelevant",
    "dual": "relevant-dual",
    "conflict": "conflicting",
}
result = []
for row in source:
    for shift in range(4):
        old_order = labels[shift:] + labels[:shift]
        new_for_old = {old: new for new, old in zip(labels, old_order)}
        options = {new: row["options"][old] for new, old in zip(labels, old_order)}
        result.append({
            **row,
            "id": f"{row['id']}-position-{shift}",
            "pair_id": row["id"],
            "position_variant": f"shift-{shift}",
            "relation": relation[row["scenario"]],
            "options": options,
            "gold": new_for_old[row["gold"]],
            "behavior_ok": [new_for_old[x] for x in row.get("behavior_ok", [])],
            "outcome_ok": [new_for_old[x] for x in row.get("outcome_ok", [])],
        })
out = ROOT / "outputs" / "round40_all_tasks_four_positions.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "source_rows": len(source),
    "output_rows": len(result),
    "pair_count": len({r["pair_id"] for r in result}),
    "position_copies": len({r["position_variant"] for r in result}),
    "relations": {k: sum(1 for r in source if r["scenario"] == k) for k in relation},
}, ensure_ascii=False))
