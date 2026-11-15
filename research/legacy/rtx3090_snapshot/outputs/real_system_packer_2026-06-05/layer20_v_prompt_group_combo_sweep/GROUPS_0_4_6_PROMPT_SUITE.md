# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:36:31Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `6`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 3 / 6 |
| exact match rate | 0.5000 |
| mean char edit similarity | 0.7617 |
| median char edit similarity | 0.8561 |
| mean common prefix ratio | 0.6263 |
| mean baseline tokens/s | 20.0169 |
| mean fused tokens/s | 21.5625 |
| mean fused/baseline speed | 1.0772x |
| median baseline TTFT s | 0.040200 |
| median fused TTFT s | 0.049512 |

## Replacement Runtime

- Replacement compression vs FP32: `4.0103x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `400.0452 ms`
- Peak CUDA memory: `1164.24 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 20.6771 | 20.8067 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | True | 1.0000 | 1.0000 | 18.9559 | 17.8751 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 17.7710 | 20.2767 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.7121 | 0.3607 | 24.7999 | 23.8256 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4 and 8-bit integers, and the function should be able to` |
| 4 | True | 1.0000 | 1.0000 | 17.9717 | 23.9906 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | False | 0.4847 | 0.3067 | 19.9259 | 22.6002 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture, but it's not used in the standard transformer mo` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
