# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:55:55Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `6`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 5 / 6 |
| exact match rate | 0.8333 |
| mean char edit similarity | 0.9700 |
| median char edit similarity | 1.0000 |
| mean common prefix ratio | 0.9612 |
| mean baseline tokens/s | 24.7074 |
| mean fused tokens/s | 23.1713 |
| mean fused/baseline speed | 0.9378x |
| median baseline TTFT s | 0.044659 |
| median fused TTFT s | 0.049096 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9484x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `751.5440 ms`
- Peak CUDA memory: `1164.42 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | True | 1.0000 | 1.0000 | 27.8112 | 16.7717 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` |
| 1 | False | 0.8198 | 0.7673 | 20.8924 | 25.5639 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 20.5263 | 25.5793 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | True | 1.0000 | 1.0000 | 26.1170 | 26.5917 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` |
| 4 | True | 1.0000 | 1.0000 | 23.3722 | 26.3142 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | True | 1.0000 | 1.0000 | 29.5252 | 18.2068 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
