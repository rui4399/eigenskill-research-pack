# CSI Formal Matrix & Intervention Fastcheck Summary (2026-11-21)

This note summarizes the sanitized outcomes from the `csi_full_20261121` and `csi_extension_20261121` quantization experiments. All claims remain bounded to the tested models, calibration pools, and evaluation settings.

## 1. Rank Stability Across Sample Sizes (`Exp 1`)

- **Models**: Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct, Qwen2.5-3B-Instruct
- **Domains**: WikiText-2 (256-passage pool), GSM8K (256-question pool), and cross-domain (WikiText-2 vs GSM8K)
- **Method**: Per-projection symmetric group-128 W4 RTN fake quantization; ranked by `max(0, delta_NLL / tokens) / params`. Stability criterion: mean Spearman `rho >= 0.90` and Top-20 Jaccard `>= 0.80` sustained across subsequent `n`.

| Model | Domain | `rho(2)` | `rho(16)` | `rho(128)` | `rho(128)` 95% Interval | Top-20 `J(128)` | Reached Threshold |
|---|---|---:|---:|---:|---|---:|---|
| Qwen2.5-0.5B | WikiText-2 | 0.145 | 0.459 | 0.793 | 0.779, 0.806 | 0.623 | Not reached by 128 |
| Qwen2.5-0.5B | GSM8K | 0.308 | 0.708 | 0.927 | 0.918, 0.936 | 0.924 | `n = 128` |
| Qwen2.5-0.5B | WikiText-2 vs GSM8K | 0.097 | 0.259 | 0.340 | 0.314, 0.368 | 0.445 | — |
| Qwen2.5-1.5B | WikiText-2 | 0.113 | 0.333 | 0.678 | 0.659, 0.694 | 0.628 | Not reached by 128 |
| Qwen2.5-1.5B | GSM8K | 0.222 | 0.562 | 0.871 | 0.854, 0.887 | 0.704 | Not reached by 128 |
| Qwen2.5-1.5B | WikiText-2 vs GSM8K | 0.100 | 0.185 | 0.315 | 0.298, 0.334 | 0.331 | — |
| Qwen2.5-3B | WikiText-2 | 0.094 | 0.283 | 0.654 | 0.629, 0.679 | 0.461 | Not reached by 128 |
| Qwen2.5-3B | GSM8K | 0.157 | 0.343 | 0.698 | 0.681, 0.717 | 0.621 | Not reached by 128 |
| Qwen2.5-3B | WikiText-2 vs GSM8K | 0.088 | 0.115 | 0.153 | 0.131, 0.176 | 0.281 | — |

### Non-Overlap Extension (`csi_extension_20261121`)

- Qwen2.5-0.5B on non-overlapping WikiText-2 chunks (pool=32, `n=16`, 169 shared modules, 1 pair): `score/cost Spearman = 0.5599`, `Top-20 Jaccard = 0.5385`, `positive-set Jaccard = 0.6304`.

## 2. Activation Proxy `A_i` vs Per-Projection Intervention (`Exp 2–3` & `intervention_fastcheck`)

- Activation second moment `A_i` exhibited near-`1.0` cross-split rank stability (`rho >= 0.999` within-domain at `n=4/128`), yet weak alignment with actual W4 intervention NLL ranking (`A-CSI rho` ranged `-0.018` to `0.253`).
- Consequently, earlier `A_i`-based downstream runs on Qwen2.5-1.5B (`Exp 2B–4`) produced only 2 distinct 4.5-bit vectors across 90 conditions (zero/near-zero split variance due to proxy rigidity) and were halted from expansion and retained solely as a proxy baseline.
- **Corrected Intervention Fastcheck (Qwen2.5-1.5B, WikiText-2, `n=8`, 10 outer splits, 4.4994-bit target, group-128 RTN, 1024-ctx)**:

| Method | Distinct Vectors / 10 | Mean Param-Weighted Bit Diff | Mean PPL | Sample SD | Worst PPL | vs Matched `A_i` Mean |
|---|---:|---:|---:|---:|---:|---:|
| `A_i` (matched sample proxy) | 2 / 10 | 0.072% | 10.483976 | 0.002280 | 10.484696 | +0.000000 |
| `single` (intervention) | 10 / 10 | 4.974% | 10.413314 | 0.026808 | 10.456758 | -0.070662 |
| `boot_mean` (10 resamples) | 10 / 10 | 2.473% | 10.430982 | 0.026160 | 10.474693 | -0.052994 |
| `boot_risk` (mean + 0.25 SD) | 10 / 10 | 2.332% | 10.428635 | 0.029169 | 10.474693 | -0.055341 |

### Boundary & Interpretation

- `single` intervention achieves lower mean PPL than `A_i` (`-0.0707`) but shows genuine cross-split fluctuation (`SD = 0.026808`).
- `boot_mean` cut allocation distance by `50.28%`, but did not simultaneously improve mean PPL (`+0.017668` vs `single`) and worst PPL (`+0.017935`).
- Descriptive single-model evidence only; does not establish general cross-family superiority or downstream accuracy/calibration improvement.
