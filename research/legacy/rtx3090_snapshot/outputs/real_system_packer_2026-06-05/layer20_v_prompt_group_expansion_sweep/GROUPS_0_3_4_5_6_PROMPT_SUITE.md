# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:45:35Z`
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
| mean char edit similarity | 0.7562 |
| median char edit similarity | 0.8333 |
| mean common prefix ratio | 0.6324 |
| mean baseline tokens/s | 24.7129 |
| mean fused tokens/s | 22.5981 |
| mean fused/baseline speed | 0.9144x |
| median baseline TTFT s | 0.038529 |
| median fused TTFT s | 0.041570 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9688x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `401.1734 ms`
- Peak CUDA memory: `1164.36 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 24.6770 | 19.4182 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | True | 1.0000 | 1.0000 | 23.2179 | 22.5656 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 23.6582 | 25.1578 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.6667 | 0.3607 | 25.2103 | 24.6344 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4-byte and 8-byte integers. The function should be able ` |
| 4 | True | 1.0000 | 1.0000 | 26.3340 | 18.9211 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | False | 0.4969 | 0.3436 | 25.1801 | 24.8913 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture. The QKV projections are used to map the input to` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
