# Context Ratio, Small-Model & Q4-Only Study Summary (2026-12-04 ~ 2026-12-12)

This note summarizes the December 2026 study progression and exact status boundaries across context-budget probes, Q4 choice/agent benchmarks, and multi-model Q4 evaluation.

## 1. Context-Ratio & Architecture Probes (2026-12-04 ~ 12-08)

- **Multi-Architecture Design (`2026-12-04`)**: Defined controlled evaluation axes across sequence mixers (full vs hybrid DeltaNet/attention), FFN (Dense vs MoE), and depth (fixed vs recurrent loop), keeping Qwen3.5-0.8B/2B as anchors alongside ARLoop and MoE candidates.
- **Paired Evidence Pilots (`2026-12-05 ~ 12-06`)**:
  - 32-run paired pilot (27B/35B Q6, 8 tasks): ceiling at `8/8` verdict accuracy for both baseline and skill conditions (`+0.0 pp`).
  - 72-run 4K-context load study (`short` vs `archive`): recoverable semantic accuracy `6/6` across all cells; strict JSON compliance improved on 27B archive (`3/6 -> 6/6` compact, `5/6` full) solely due to markdown code-fence formatting differences.
  - 156-run max-context study (65,536 and 262,144 configured windows, `0.5%`–`20%` skill ratios, up to 55,191 total prompt tokens): completed `156/156` with byte-identical cross-window anchor checks (`36` pairs).
- **Official Bank & Scope Pivot (`2026-12-07 ~ 12-08`)**:
  - Collected `121/512` responses on the 27B/35B official MMLU-Pro/SuperGPQA subset and froze a disjoint `37,238`-question (`223,428`-response) full-bank extension cohort (`STOP_AUTOMATIC_LAUNCH` engaged; never executed).
  - Transitioned on `2026-12-08` to **Q4-only local evaluation** anchored on `Qwen3.5-9B-Q4_K_M` (`q4_0` KV) and five small Q4 models.

## 2. Qwen3.5-9B Q4 & Five Small Q4 Models (2026-12-09)

- **Qwen3.5-9B Q4 Official Choice Holdout**: Completed **`9,216 / 9,216`** responses (512 official math/economics questions x 2 configured contexts `65,536` and `262,144` x 9 conditions covering `0.5%`–`20%` plus absolute-token cross-window anchors `1,311` and `13,107`).
  - Independent read-only audit of all `9,216` responses found 0 errors.
  - At `262,144` context with matched `13,107`-token length, workflow text (`185/512`) scored lower than length-matched unrelated catalog prose (`220/512`): `33` improved vs `68` degraded (`-6.8359375` percentage points, two-sided exact McNemar `p = 0.00064125`, conservative 2-comparison upper bound `p = 0.00128250`).
  - Scope boundary: applies strictly to the tested programming-workflow text on single-token math/economics questions under Q4 deployment; does not establish universal Skill Tax or quantization causality.
- **Five Small Q4 Models Smoke**: Verified `MiniCPM5-2B`, `WeMM-Ecom-2B`, `Sico-GUI-2B`, `Qwen3.5-0.8B`, and `SmolLM3-3B` (all `MOSTLY_Q4_K_M`), saving `19` text requests + `1` tool call + `3` image probes (`99` total) per model.

## 3. Q4-Only SkillsBench & Length Replication (`2026-12-09 ~ 12-12`)

- **32-Question Reasoning Screening**: `256 / 256` responses completed across 8 conditions (Zero-shot CoT, Plan-and-Solve, Plan-and-Solve+, Least-to-Most, Step-Back, BoT template, baseline, and `old-pack-3277`), with `188` hitting the 384-token reasoning cap.
- **Sandboxed Multi-Turn Agent Suites (v2, after fixing XML `terminal`/`code_exec` dispatch from v1)**:

| Suite | Audited UTC | Completed / Planned | Responses | Whole-Task Passes | Notes |
|---|---|---:|---:|---:|---|
| `q4_multimodel_tasks_v2` | 2026-12-10 | 180 / 180 | 3,349 | 0 | 6 models x 8 skills (60s tool budget); 24 unparsed XML responses (MiniCPM5) |
| `q4_prospective_tasks_v2` | 2026-12-11 | 191 / 192 | 3,530 | 0 | 190 audited at snapshot + 1 harness exclusion (360s tool budget) |
| `q4_supplement_tasks_v2` | 2026-12-12 | 72 / 72 | — | 0 | 6 models x 3 tasks x 4 conditions (360s tool budget) |

- **Disjoint 512-Question Length Replication (`0%`–`10%` range)**:
  - Planned `13,312` responses across `65,536` and `262,144` windows using shared absolute-token anchors (`328`, `655`, `1,311`, `3,277`, `6,553` + `13,107`/`26,214` at 262K).
  - Current status: paused at **`3,617 / 5,632`** in the `65,536`-context stage (`2026-12-12T04:26:56Z`) after the supervisor's 1800s heartbeat check encountered a missing `import os`; fixed on `2026-12-12` and ready for `--resume` without altering frozen protocols or hashes.
