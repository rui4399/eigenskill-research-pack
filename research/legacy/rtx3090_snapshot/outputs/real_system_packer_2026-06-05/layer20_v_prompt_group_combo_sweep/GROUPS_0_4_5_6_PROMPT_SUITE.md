# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:35:52Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `6`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 4 / 6 |
| exact match rate | 0.6667 |
| mean char edit similarity | 0.8476 |
| median char edit similarity | 1.0000 |
| mean common prefix ratio | 0.7418 |
| mean baseline tokens/s | 24.0676 |
| mean fused tokens/s | 21.2253 |
| mean fused/baseline speed | 0.8819x |
| median baseline TTFT s | 0.046418 |
| median fused TTFT s | 0.059636 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9894x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `436.9221 ms`
- Peak CUDA memory: `1164.30 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 22.2334 | 17.1248 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | True | 1.0000 | 1.0000 | 25.8467 | 23.6092 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 24.9501 | 22.9156 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.7121 | 0.3607 | 25.9263 | 21.7568 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4 and 8-bit integers, and the function should be able to` |
| 4 | True | 1.0000 | 1.0000 | 21.5606 | 18.6575 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | True | 1.0000 | 1.0000 | 23.8886 | 23.2878 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
