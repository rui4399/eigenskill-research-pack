from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parent / "experiments" / "eigenskill_real_skills" / "outputs"
hidden = torch.load(ROOT / "round42_qwen35_08_relevant.hidden.pt", map_location="cpu", weights_only=True)
meta = [json.loads(x) for x in (ROOT / "round42_qwen35_08_relevant.metadata.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
by_key = {r["key"]: r for r in meta}
tasks = sorted({r["task_id"] for r in meta})
pair_by_task = {r["task_id"]: r["pair_id"] for r in meta}
layers = sorted(int(x) for x in next(iter(hidden.values())).keys())


def build_layer(layer):
    X, y, groups, baseline = [], [], [], []
    for task in tasks:
        f = by_key[f"{task}|full"]
        c = by_key[f"{task}|format-control"]
        hf = hidden[f["key"]][str(layer)].numpy()
        hc = hidden[c["key"]][str(layer)].numpy()
        d = hf - hc
        denom = np.linalg.norm(hf) * np.linalg.norm(hc) + 1e-8
        X.append([np.linalg.norm(d), float(np.dot(hf, hc) / denom), np.linalg.norm(hf), np.linalg.norm(hc)])
        # Positive label means full caused a previously correct format answer to fail.
        y.append(int(bool(c["correct"]) and not bool(f["correct"])))
        groups.append(pair_by_task[task])
        baseline.append([float(c["margin"]), float(f["margin"]), int(f["position_variant"].split("-")[-1])])
    return np.asarray(X), np.asarray(y), np.asarray(groups), np.asarray(baseline)


def grouped_auc(X, y, groups):
    preds = np.full(len(y), np.nan)
    unique = sorted(set(groups))
    for g in unique:
        train = groups != g
        test = groups == g
        if len(set(y[train])) < 2:
            continue
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))
        clf.fit(X[train], y[train])
        preds[test] = clf.predict_proba(X[test])[:, 1]
    mask = np.isfinite(preds)
    return float(roc_auc_score(y[mask], preds[mask])) if len(set(y[mask])) == 2 else None


result = {"sample_count": len(tasks), "pair_count": len(set(pair_by_task.values())), "positive_count": None, "layers": {}}
for layer in layers:
    X, y, groups, baseline = build_layer(layer)
    result["positive_count"] = int(y.sum())
    result["layers"][str(layer)] = {
        "delta_norm_auc": grouped_auc(X[:, [0]], y, groups),
        "delta_cosine_auc": grouped_auc(X[:, [1]], y, groups),
        "hidden_scalar_auc": grouped_auc(X, y, groups),
        "margin_baseline_auc": grouped_auc(baseline[:, [0, 1]], y, groups),
        "position_baseline_auc": grouped_auc(baseline[:, [2]], y, groups),
    }

(ROOT / "round42_hidden_prediction_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
