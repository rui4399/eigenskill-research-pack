from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
src = ROOT / "outputs" / "round36_externalized_tasks.json"
dst = ROOT / "outputs" / "round38_debug_position_pairs.json"
rows = json.loads(src.read_text(encoding="utf-8"))
rows = [row for row in rows if row["skill_a"] == "systematic-debugging"]
labels = ["A", "B", "C", "D"]
result = []
for row in rows:
    result.append({**row, "pair_id": row["id"], "position_variant": "original"})
    gold_index = labels.index(row["gold"])
    target_index = (gold_index + 1) % len(labels)
    permutation = labels[:]
    permutation[gold_index], permutation[target_index] = permutation[target_index], permutation[gold_index]
    options = {new: row["options"][old] for new, old in zip(labels, permutation)}
    reverse = {
        **row,
        "id": row["id"] + "-position-reversed",
        "pair_id": row["id"],
        "position_variant": "reversed",
        "options": options,
        "gold": labels[target_index],
        "behavior_ok": [labels[target_index] if x == row["gold"] else x for x in row["behavior_ok"]],
        "outcome_ok": [labels[target_index] if x == row["gold"] else x for x in row["outcome_ok"]],
    }
    result.append(reverse)
dst.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"source_rows": len(rows), "output_rows": len(result), "pairs": len(rows)}, ensure_ascii=False))
