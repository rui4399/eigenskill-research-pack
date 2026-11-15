# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-05T23:37:10Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `6`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 1 / 6 |
| exact match rate | 0.1667 |
| mean char edit similarity | 0.6639 |
| median char edit similarity | 0.6816 |
| mean common prefix ratio | 0.4753 |
| mean baseline tokens/s | 22.2278 |
| mean fused tokens/s | 21.5825 |
| mean fused/baseline speed | 0.9710x |
| median baseline TTFT s | 0.046825 |
| median fused TTFT s | 0.068865 |

## Replacement Runtime

- Replacement compression vs FP32: `4.0313x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `1728 / 576`
- Cache hits / misses: `1152 / 576`
- Fused CUDA event sum: `403.0865 ms`
- Peak CUDA memory: `1164.17 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | False | 0.3735 | 0.0904 | 24.1729 | 16.8752 | ` Also, explain the difference between mixed-precision and single-precision. \| Also, explain the dif` | ` Also, explain why it is important to use mixed-precision in machine learning models, and provide an` |
| 1 | False | 0.8113 | 0.7673 | 21.7368 | 21.8827 | ` The task is to implement a model quantization strategy that reduces the model's computational compl` | ` The task is to implement a model quantization strategy that reduces the model's computational compl` |
| 2 | True | 1.0000 | 1.0000 | 16.8521 | 21.8174 | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` | ` (Assume that the row is a 4-bit wide row, and that the row is a 4-bit wide row, and that the row is` |
| 3 | False | 0.7121 | 0.3607 | 22.1489 | 22.1920 | ` The function should be able to handle both INT4 and INT8 data types, and should be able to handle b` | ` The function should be able to handle both 4 and 8-bit integers, and the function should be able to` |
| 4 | False | 0.6512 | 0.3265 | 22.9734 | 23.2538 | ` Explain each reason. Answer: The main idea is that **calibration data** can affect the **quantizati` | ` Explain each reason. Answer: The main idea is to explain why calibration data can affect the quanti` |
| 5 | False | 0.4356 | 0.3067 | 25.4827 | 23.4742 | ` QKV is a key part of the transformer architecture. The key part is the attention mechanism. The att` | ` QKV is a key part of the transformer architecture, and it's used to do the following: a. __________` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
