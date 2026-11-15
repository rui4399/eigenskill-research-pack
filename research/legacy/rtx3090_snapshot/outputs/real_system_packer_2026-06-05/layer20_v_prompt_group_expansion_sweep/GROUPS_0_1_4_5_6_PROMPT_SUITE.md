# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:44:22Z`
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
| mean baseline tokens/s | 23.5313 |
| mean fused tokens/s | 18.8604 |
| mean fused/baseline speed | 0.8015x |
| median baseline TTFT s | 0.035086 |
| median fused TTFT s | 0.328078 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9688x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `2645.6346 ms`
- Peak CUDA memory: `1164.36 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 21.9717 | 13.7341 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | True | 1.0000 | 1.0000 | 24.0664 | 18.1988 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 22.4893 | 19.9004 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.7121 | 0.3607 | 27.0431 | 23.1939 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4 and 8-bit integers, and the function should be able to` |
| 4 | True | 1.0000 | 1.0000 | 25.6171 | 17.6567 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` |
| 5 | True | 1.0000 | 1.0000 | 20.0003 | 20.4786 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
