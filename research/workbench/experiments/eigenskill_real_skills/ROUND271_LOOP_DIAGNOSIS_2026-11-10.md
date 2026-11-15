# R271 Qwen loop diagnosis

Scope: two Format-only engineering smokes on the same old authored Debugging fixture. Neither is R271 Skill utility data.

## Frozen-record audit

The first run rendered each tool result as a plain `user` message. Read-only replay of the stored messages with the exact Qwen3.5 tokenizer found the expected tool content in the rendered prompt. Token counts matched all ten recorded turns. The first `read_file(TASK.md)` returned new task information; the next nine had the same action parameters, unchanged task-file hash and unchanged workspace. The diagnostic redundant-action rate was 9/10, and only 1/10 actions advanced observed state. These are descriptive measures for one run, not a model-level estimate.

The Qwen template supports a native `tool` role, rendering feedback inside `<tool_response>`. We corrected the backend's role mapping and reran the same Format-only fixture. The model then read the task and ran the public test. It next tried to write `solution.py`, but generated an extremely long JSON `content` string with repeated example calls. The write action reached the 768-token per-turn limit and was truncated. Seven subsequent attempts repeated the incomplete write; the 5120-token total budget was exhausted. No write was accepted. The independent final-snapshot score replay matched the original score. Raw record: `outputs/round271_qwen_format_smoke_tool_role.json`.

This comparison shows the original repetition was confounded by tool-role rendering. The corrected run shows a separate action-serialization and generation-budget failure. It does not establish a general Qwen planning deficit or a Skill adaptation effect.

## Engineering consequence

The current loop logs protocol errors as tool feedback and does not auto-correct the model. Any future loop detector should only mark repeated actions using operation, canonical arguments, relevant file revision/content hash and whether feedback added information. It should not silently alter the action or use condition-specific rescue prompts. The decision to terminate on repetition must be frozen before efficacy testing and applied to all conditions.

Next, a separate old-fixture engineering check can compare a shorter structured patch action or constrained JSON generation. That would be an interface development experiment, not a continuation of these two smoke records or a Skill efficacy sample.
