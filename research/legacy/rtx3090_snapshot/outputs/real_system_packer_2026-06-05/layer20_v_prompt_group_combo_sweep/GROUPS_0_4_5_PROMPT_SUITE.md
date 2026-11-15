# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:35:14Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `6`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 2 / 6 |
| exact match rate | 0.3333 |
| mean char edit similarity | 0.7380 |
| median char edit similarity | 0.7390 |
| mean common prefix ratio | 0.6100 |
| mean baseline tokens/s | 26.9014 |
| mean fused tokens/s | 19.0096 |
| mean fused/baseline speed | 0.7066x |
| median baseline TTFT s | 0.035917 |
| median fused TTFT s | 0.321623 |

## Replacement Runtime

- Replacement compression vs FP32: `4.0103x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `2469.8187 ms`
- Peak CUDA memory: `1164.24 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 24.6411 | 14.5419 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | False | 0.8113 | 0.7673 | 27.2675 | 20.9550 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 28.7455 | 21.5502 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.6667 | 0.3607 | 26.1647 | 18.3805 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4-byte and 8-byte integers. The function should be able ` |
| 4 | True | 1.0000 | 1.0000 | 23.6462 | 19.3445 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | False | 0.5767 | 0.4417 | 30.9434 | 19.2857 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture. The key part is the projection of the input to t` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
