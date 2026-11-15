from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import torch


def cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(torch.nn.functional.cosine_similarity(a[None], b[None]).item())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hidden", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--permutations", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=20261108)
    args = ap.parse_args()
    hidden = torch.load(args.hidden, map_location="cpu", weights_only=True)
    meta = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    # key: task|condition|stage; task metadata is embedded in the jsonl beside the hidden file.
    hidden_path = Path(args.hidden)
    rows_path = Path(str(hidden_path).replace(".hidden.pt", ".jsonl"))
    rows = [json.loads(x) for x in rows_path.read_text(encoding="utf-8").splitlines()]
    task_info = {r["task_id"]: r for r in rows if r["stage"] == 1}
    relations = sorted({r["relation"] for r in task_info.values()})
    tasks = sorted(task_info)
    layers = [str(x) for x in meta["layers"]]
    stages = [1, 2, 3]
    result = {"meta": meta, "tasks": len(tasks), "relations": relations, "analysis": {}}
    random.seed(args.seed)
    for layer in layers:
        for stage in stages:
            features = {}
            for task in tasks:
                kf = f"{task}|full|stage{stage}"
                kc = f"{task}|format-control|stage{stage}"
                kw = f"{task}|wrong|stage{stage}"
                u = hidden[kf][layer].float() - hidden[kc][layer].float()
                w = hidden[kw][layer].float() - hidden[kc][layer].float()
                features[task] = {"relation": task_info[task]["relation"], "u": u, "w": w}
            per_rel = {}
            for rel in relations:
                fs = [v["u"] for v in features.values() if v["relation"] == rel]
                ws = [v["w"] for v in features.values() if v["relation"] == rel]
                centroid = torch.stack(fs).mean(0)
                per_rel[rel] = {
                    "n": len(fs),
                    "full_minus_format_norm_mean": float(torch.stack([x.norm() for x in fs]).mean()),
                    "wrong_minus_format_norm_mean": float(torch.stack([x.norm() for x in ws]).mean()),
                    "full_minus_format_centroid_norm": float(centroid.norm()),
                    "full_minus_format_within_cosine_mean": float(torch.stack([torch.nn.functional.cosine_similarity(x[None], centroid[None]) for x in fs]).mean()),
                }
            # Leave-one-pair-out nearest-centroid classifier on the delta vectors.
            correct = 0
            total = 0
            for task, item in features.items():
                centroids = {}
                for rel in relations:
                    pool = [v["u"] for t, v in features.items() if v["relation"] == rel and t != task]
                    centroids[rel] = torch.stack(pool).mean(0)
                scores = {rel: cosine(item["u"], c) for rel, c in centroids.items()}
                pred = max(scores, key=scores.get)
                correct += int(pred == item["relation"])
                total += 1
            key = f"layer{layer}|stage{stage}"
            observed = correct / total
            labels = [features[t]["relation"] for t in tasks]
            perm_acc = []
            for _ in range(args.permutations):
                shuffled = labels[:]
                random.shuffle(shuffled)
                shuffled_features = {t: {**features[t], "relation": shuffled[i]} for i, t in enumerate(tasks)}
                pc = 0
                for task, item in shuffled_features.items():
                    centroids = {}
                    for rel in relations:
                        pool = [v["u"] for t, v in shuffled_features.items() if v["relation"] == rel and t != task]
                        centroids[rel] = torch.stack(pool).mean(0)
                    pred = max(relations, key=lambda rel: cosine(item["u"], centroids[rel]))
                    pc += int(pred == shuffled_features[task]["relation"])
                perm_acc.append(pc / total)
            result["analysis"][key] = {
                "per_relation": per_rel, "loo_centroid_accuracy": observed, "loo_n": total,
                "label_permutation": {"n": args.permutations, "seed": args.seed,
                                       "p_ge_observed": sum(x >= observed for x in perm_acc) / len(perm_acc),
                                       "null_mean": sum(perm_acc) / len(perm_acc)},
            }
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
