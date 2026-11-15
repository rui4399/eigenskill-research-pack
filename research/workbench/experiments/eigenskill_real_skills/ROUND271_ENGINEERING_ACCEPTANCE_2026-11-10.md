# R271 Engineering Acceptance Update

Status: development engineering only. No Skill utility measurement or 160-run matrix was started.

## Verified this round

- A dedicated WSL virtual environment at `/home/rui/.venvs/eigenskill-r271-mcp` installed the R174 lockfile, including MCP SDK 1.30.0. The historical R174 real stdio validation passed again: three authored server variants, with only the gold variant passing.
- An authored MCP fixture was copied into a fresh development workspace. `round271_mcp_smoke.py` exercised real stdio initialization, tool discovery, legal pagination calls, invalid-argument rejection, and a hidden expected-record check. Gold passed; buggy failed. Its report is `outputs/round271_mcp_authored_smoke.json`. This service is not model-generated and is not yet run through the R271 model-code sandbox.
- Verification now accepts named claims with evidence call IDs. Evidence must be a current-revision check for the same named claim. Human positive and negative fixtures cover correct claims, contradictory claims, swapped evidence, missing evidence, stale evidence, and foreign call IDs. `outputs/round271_engine_selfcheck.json` is the machine-readable selfcheck.
- A real Qwen3.5-0.8B BF16 Format-only smoke ran on one old artificial Debugging fixture. It made ten valid but identical `read_file(TASK.md)` calls and terminated at the decision budget. Prompt token counts rose from 119 to 1253 with no truncation. The functional test failed. The raw messages and score are in `outputs/round271_qwen_format_smoke.json`. An unchanged repeat with final snapshot persistence and independent score replay is in `outputs/round271_qwen_format_smoke_replay.json`; the replay matched. These are interface diagnoses, not Skill results.
- `round271_rule_compiler.py` produces line- and SHA256-traceable bullet candidates with semantic fields explicitly left unreviewed. On the local systematic-debugging SKILL.md it found 129 candidates. This is extraction, not validated rule parsing.

## Still blocking 160 runs

- The real-model smoke demonstrated repeated tool actions, not successful end-to-end task completion. No prompt iteration was done on the observed failure.
- MCP model-authored code cannot yet be run through the isolated stdio transport and independently scored. The authored SDK probe alone does not meet this gate.
- Four domain-specific human reference workflows, 32 new scenarios with reference and targeted-mutant acceptance, two independent human reviews, and frozen five-condition manifests remain incomplete.
- Current verification checks are authored public scripts; a per-scenario claim schema and hidden claim oracle must be reviewed before freeze.
- The Linux namespace runner has read-only workspace, no network, resource limits, and path-isolation probes from R172. The new MCP SDK transport runs outside that runner, so its sandbox boundary remains unresolved. The existing runner does not provide seccomp certification.

VWC stays a secondary outcome. Functional success and verified process completion must be reported separately.
