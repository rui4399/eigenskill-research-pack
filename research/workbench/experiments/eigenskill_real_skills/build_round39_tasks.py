from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
rows = json.loads((ROOT / "outputs" / "round36_externalized_tasks.json").read_text(encoding="utf-8"))
rows = [row for row in rows if row["skill_a"] == "systematic-debugging"]
labels = ["A", "B", "C", "D"]
result = []
for row in rows:
    for shift in range(4):
        old_order = labels[shift:] + labels[:shift]
        options = {new: row["options"][old] for new, old in zip(labels, old_order)}
        gold = labels[old_order.index(row["gold"])]
        result.append({
            **row,
            "id": f"{row['id']}-position-{shift}",
            "pair_id": row["id"],
            "position_variant": f"shift-{shift}",
            "options": options,
            "gold": gold,
        })
out = ROOT / "outputs" / "round39_debug_four_positions.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"source_rows": len(rows), "output_rows": len(result), "position_copies": 4}, ensure_ascii=False))
