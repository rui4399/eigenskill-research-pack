# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-06T00:54:00Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `12`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 10 / 12 |
| exact match rate | 0.8333 |
| mean char edit similarity | 0.9058 |
| median char edit similarity | 1.0000 |
| mean common prefix ratio | 0.8553 |
| mean baseline tokens/s | 23.6878 |
| mean fused tokens/s | 23.1985 |
| mean fused/baseline speed | 0.9793x |
| median baseline TTFT s | 0.040115 |
| median fused TTFT s | 0.044779 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9484x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `3456 / 1152`
- Cache hits / misses: `2304 / 1152`
- Fused CUDA event sum: `492.8290 ms`
- Peak CUDA memory: `1164.42 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | True | 1.0000 | 1.0000 | 21.4266 | 20.9543 | ` The summary should include the following points: 1) the use of mixed-precision in the training phas` | ` The summary should include the following points: 1) the use of mixed-precision in the training phas` |
| 1 | True | 1.0000 | 1.0000 | 24.6659 | 23.1455 | ` The JSON should be valid and have the correct syntax. Answer:  ```json {   "method": "calibration",` | ` The JSON should be valid and have the correct syntax. Answer:  ```json {   "method": "calibration",` |
| 2 | True | 1.0000 | 1.0000 | 24.4751 | 25.8915 | ` The answer is 1000. So, the answer is 1000. Answer: 1000  The question asks how many` | ` The answer is 1000. So, the answer is 1000. Answer: 1000  The question asks how many` |
| 3 | True | 1.0000 | 1.0000 | 22.6145 | 25.5838 | ` The function should take a 2D array of integers, and return a 2D array of integers. The function sh` | ` The function should take a 2D array of integers, and return a 2D array of integers. The function sh` |
| 4 | True | 1.0000 | 1.0000 | 24.9186 | 23.0824 | ` The answer should be in a sentence. Answer: The prompt-conditioned precision guard might overfit a ` | ` The answer should be in a sentence. Answer: The prompt-conditioned precision guard might overfit a ` |
| 5 | True | 1.0000 | 1.0000 | 22.4243 | 20.2259 | ` Also, explain in one sentence why higher precision can sometimes make a quantized replacement more ` | ` Also, explain in one sentence why higher precision can sometimes make a quantized replacement more ` |
| 6 | True | 1.0000 | 1.0000 | 22.6048 | 21.7333 | ` The experiment should include a control group and a test group, and the results should be analyzed ` | ` The experiment should include a control group and a test group, and the results should be analyzed ` |
| 7 | False | 0.2809 | 0.0955 | 25.1431 | 25.0894 | ` Also, explain what each term means. Use the example of a specific case where the local reconstructi` | ` Also, explain why the local reconstruction error is higher than the generation-level drift. The par` |
| 8 | False | 0.5887 | 0.1683 | 23.8899 | 24.2817 | ` Also, explain what each metric represents.  **A.** **Perplexity**   **B.** **Accuracy**   **C.** **` | ` Also, explain why these metrics are important for the system's performance.  **A.** **Perplexity** ` |
| 9 | True | 1.0000 | 1.0000 | 24.2954 | 24.4364 | ` The label should be in a formal tone, and include the following elements: 1) a title, 2) a descript` | ` The label should be in a formal tone, and include the following elements: 1) a title, 2) a descript` |
| 10 | True | 1.0000 | 1.0000 | 21.5530 | 21.6975 | ` What is the purpose of the KV-cache in the attention projection replacement? What is the purpose of` | ` What is the purpose of the KV-cache in the attention projection replacement? What is the purpose of` |
| 11 | True | 1.0000 | 1.0000 | 26.2428 | 22.2596 | ` Also, explain why layer 1 may need separate treatment in QKV replacement. Additionally, explain why` | ` Also, explain why layer 1 may need separate treatment in QKV replacement. Additionally, explain why` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
