# EigenSkill & Quantization Project Roadmap (Updated 2026-12-12)

This document organizes the end-to-end research trajectory, repository branch structure, and current scope boundaries across the quantization and Skill-Model Compatibility workstreams.

## 1. Five-Stage Research Evolution

| Stage | Period | Focus | Key Verified Outputs & Boundaries |
|---|---|---|---|
| **Stage 1** | 2026-05 | OptRot & PTQ Foundations | Study notes and derivations covering OptRot, GPTQ, SmoothQuant, AWQ, QuaRot, and SpinQuant. |
| **Stage 2** | 2026-06 (early) | Overfitting Audit & Pivot to EigenSkill-Q | Audited `eigenskill_v2` (1,339/1,440 eval duplicates with train + deterministic parser bypass); constructed non-overlapping `eigenskill_quant_v0/v1` and pivoted to sensitivity-rate-distortion quantization and **Calibration Split Instability (CSI)**. |
| **Stage 3** | 2026-06 ~ 2026-07-09 | CSI Scaling, 3090 Sprint & AAAI Draft | Proved monotonic CSI-vs-`n` curves (`n=2/4/8`) on Qwen2.5-0.5B/1.5B with bootstrap CI and permutation null + Holm correction; completed Qwen2.5-1.5B full MMLU (14,042 rows) FP16 / AutoAWQ / GPTQModel comparison; drafted an 8-page reviewer-safe AAAI CSI system-audit manuscript and pushed 3B/7B/14B/Phi sprint artifacts on branch `codex/rtx3090-experiments-2026-06-16`. |
| **Stage 4A** | 2026-09 ~ 2026-11-21 | CSI Formal Matrix & Intervention Fastcheck | Completed `csi_full_20261121` Exp 1 (0.5B/1.5B/3B across WikiText-2 and GSM8K) and Exp 2A/2B/3 (1.5B). Identified divergence between activation second-moment proxy `A_i` and per-projection W4 intervention loss; tested `boot_mean` / `boot_risk` vs `single` on `n=8` (`docs/CSI_FULL_20261121_SUMMARY.md`). |
| **Stage 4B** | 2026-11-01 ~ 2026-11-20 | Skill-Model Compatibility & R1–R271 | Built a 365-candidate literature map; refuted fixed single-vector Skill mechanisms via matched controls; transitioned to replayable software-repair workflows (R271) and synchronized the self-contained archive `research/index.html` to `main`. |
| **Stage 5** | 2026-12-04 ~ 2026-12-12 | Multi-Architecture, Context Ratio & Q4-Only Matrix | Tested Q6 27B/35B context budgets (0.5%–20% across 65K/262K); evaluated Qwen3.5-9B Q4 (9,216 choice responses) + 5 small Q4 models (0.8B–3B); ran Q4-only SkillsBench multi-model/prospective/supplement v2 suites (`docs/Q4_ONLY_STUDY_202612_SUMMARY.md`). |

## 2. Repository & Branch Map

### Main Public Hub (`eigenskill-research-pack`)

| Branch | Scope | Status |
|---|---|---|
| `main` | R1–R271 archive, `research/index.html`, `docs/CONTEXT_ROUTING.md`, legacy snapshots, and `2026-12` progress summaries | Active entry branch |
| `codex/rtx3090-experiments-2026-06-16` | 2026-06 ~ 2026-07-09 3090 CSI/PTQ sprint (3B/7B/14B/Phi) and AAAI CSI paper drafts | Preserved quantization sprint branch |
| `codex/eigenskill-q-system-evidence` | 2026-06-16 75-gate ledger and Qwen2.5-1.5B IFEval PTQ baseline | Historical gate-ledger snapshot |

### Focused Private Spin-off Repositories (Frozen 2026-06-07)

- `eigenskill-q-calibration-robustness`: Calibration split instability & mixed-precision quantization split
- `csi-benchmark-suite`: CSI benchmark & statistical test split
- `eigenskill-esmp-runtime`: ESMP packed mixed-bit C++/NEON micro-kernel prototype
- `hybridskill-bypass-runtime`: Deterministic bypass runtime prototype
- `eigenswarm-vision`: Early cross-medium edge intelligence vision workspace

### Related Tooling Repository

- `Rui`: Public agent-skill platform containing general tooling skills referenced in early R271 baselines.
