import argparse
import json
from collections import defaultdict
from pathlib import Path

import torch


p = argparse.ArgumentParser()
p.add_argument("--hidden", required=True)
p.add_argument("--meta", required=True)
p.add_argument("--out", required=True)
a = p.parse_args()

h = torch.load(a.hidden, map_location="cpu", weights_only=True)
rows = [json.loads(x) for x in Path(a.meta).read_text(encoding="utf-8").splitlines() if x.strip()]
by = {r["key"]: r for r in rows}
tasks = sorted({r["task_id"] for r in rows})
conds = ["format-control", "rules-only", "structure-control"]
relations = sorted({r["relation"] for r in rows})

def pearson(xs, ys):
    x = torch.tensor(xs, dtype=torch.float64)
    y = torch.tensor(ys, dtype=torch.float64)
    if x.numel() < 3 or float(x.std()) == 0 or float(y.std()) == 0:
        return None
    return float(torch.corrcoef(torch.stack([x, y]))[0, 1])

result = {"task_count": len(tasks), "layers": {}}
for layer in range(25):
    rows_out = []
    for tid in tasks:
        meta = by[f"{tid}|format-control"]
        vf = h[f"{tid}|format-control"][str(layer)].float()
        vr = h[f"{tid}|rules-only"][str(layer)].float()
        vs = h[f"{tid}|structure-control"][str(layer)].float()
        rows_out.append({
            "relation": meta["relation"],
            "pair_id": meta["pair_id"],
            "delta_correct_rules": float(by[f"{tid}|rules-only"]["correct"]) - float(meta["correct"]),
            "delta_correct_structure": float(by[f"{tid}|structure-control"]["correct"]) - float(meta["correct"]),
            "rules_cos_format": float(torch.nn.functional.cosine_similarity(vr, vf, dim=0)),
            "structure_cos_format": float(torch.nn.functional.cosine_similarity(vs, vf, dim=0)),
            "rules_delta_norm": float((vr - vf).norm()),
            "structure_delta_norm": float((vs - vf).norm()),
        })
    layer_result = {"by_relation": {}}
    for rel in relations:
        rr = [x for x in rows_out if x["relation"] == rel]
        layer_result["by_relation"][rel] = {
            "n_tasks": len(rr),
            "rules_delta_accuracy": sum(x["delta_correct_rules"] for x in rr) / len(rr),
            "rules_cos_delta_correct_corr": pearson([x["rules_cos_format"] for x in rr], [x["delta_correct_rules"] for x in rr]),
            "rules_norm_delta_correct_corr": pearson([x["rules_delta_norm"] for x in rr], [x["delta_correct_rules"] for x in rr]),
            "structure_cos_delta_correct_corr": pearson([x["structure_cos_format"] for x in rr], [x["delta_correct_structure"] for x in rr]),
        }
    result["layers"][str(layer)] = layer_result

Path(a.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result["layers"]["11"], indent=2))
