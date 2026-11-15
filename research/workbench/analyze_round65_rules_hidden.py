import argparse
import json
from pathlib import Path

import torch


parser = argparse.ArgumentParser()
parser.add_argument("--hidden", required=True)
parser.add_argument("--meta", required=True)
parser.add_argument("--out", required=True)
args = parser.parse_args()

hidden = torch.load(args.hidden, map_location="cpu", weights_only=True)
rows = [json.loads(x) for x in Path(args.meta).read_text(encoding="utf-8").splitlines() if x.strip()]
by = {r["key"]: r for r in rows}
tasks = sorted({r["task_id"] for r in rows})
conds = ["format-control", "rules-only", "structure-control"]
res = {"task_count": len(tasks), "layers": {}}
pairs = [("rules-only", "format-control"), ("structure-control", "format-control"), ("rules-only", "structure-control")]

for layer in range(25):
    cos = []
    margin = []
    for tid in tasks:
        vs = {c: hidden[f"{tid}|{c}"][str(layer)].float() for c in conds}
        for x, y in pairs:
            cos.append((x, y, float(torch.nn.functional.cosine_similarity(vs[x], vs[y], dim=0))))
        for c in conds:
            margin.append((c, float(by[f"{tid}|{c}"]["margin"]), float(by[f"{tid}|{c}"]["correct"])))
    res["layers"][str(layer)] = {
        "cosine_mean": {f"{x}|{y}": sum(v for a, b, v in cos if a == x and b == y) / len([1 for a, b, v in cos if a == x and b == y]) for x, y in pairs},
        "margin_mean": {c: sum(v for x, v, k in margin if x == c) / len([1 for x, v, k in margin if x == c]) for c in conds},
        "accuracy": {c: sum(k for x, v, k in margin if x == c) / len([1 for x, v, k in margin if x == c]) for c in conds},
    }

Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
print(json.dumps(res["layers"]["11"], indent=2))
