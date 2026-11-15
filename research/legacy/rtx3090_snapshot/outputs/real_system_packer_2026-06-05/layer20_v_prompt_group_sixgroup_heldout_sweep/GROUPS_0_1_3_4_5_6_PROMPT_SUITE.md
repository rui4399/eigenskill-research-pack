# Fused ESMP QKV Prompt-Suite Comparison

Date: `2026-06-06T00:51:19Z`
Model: `Qwen/Qwen3-0.6B`
Layers: `[1, 7, 20]`
Dense roles: `[]`
Max new tokens: `32`
Sync mode: `end`
Prompts: `12`

## Aggregate

| metric | value |
|---|---:|
| exact matches | 7 / 12 |
| exact match rate | 0.5833 |
| mean char edit similarity | 0.8252 |
| median char edit similarity | 1.0000 |
| mean common prefix ratio | 0.6949 |
| mean baseline tokens/s | 26.3644 |
| mean fused tokens/s | 25.3027 |
| mean fused/baseline speed | 0.9597x |
| median baseline TTFT s | 0.036399 |
| median fused TTFT s | 0.041693 |

## Replacement Runtime

- Replacement compression vs FP32: `3.9484x`
- Dense role calls: `0`
- Wrapper calls / fused compute calls: `3456 / 1152`
- Cache hits / misses: `2304 / 1152`
- Fused CUDA event sum: `538.1263 ms`
- Peak CUDA memory: `1164.42 MiB`

## Per-Prompt

| id | exact | edit sim | prefix ratio | baseline tok/s | fused tok/s | baseline text | fused text |
|---:|---|---:|---:|---:|---:|---|---|
| 0 | True | 1.0000 | 1.0000 | 26.4165 | 21.0366 | ` The summary should include the following points: 1) the use of mixed-precision in the training phas` | ` The summary should include the following points: 1) the use of mixed-precision in the training phas` |
| 1 | True | 1.0000 | 1.0000 | 27.8706 | 19.0338 | ` The JSON should be valid and have the correct syntax. Answer:  ```json {   "method": "calibration",` | ` The JSON should be valid and have the correct syntax. Answer:  ```json {   "method": "calibration",` |
| 2 | True | 1.0000 | 1.0000 | 22.2651 | 28.9490 | ` The answer is 1000. So, the answer is 1000. Answer: 1000  The question asks how many` | ` The answer is 1000. So, the answer is 1000. Answer: 1000  The question asks how many` |
| 3 | True | 1.0000 | 1.0000 | 27.0288 | 20.8894 | ` The function should take a 2D array of integers, and return a 2D array of integers. The function sh` | ` The function should take a 2D array of integers, and return a 2D array of integers. The function sh` |
| 4 | False | 0.2771 | 0.0060 | 25.7084 | 23.1756 | ` The answer should be in a sentence. Answer: The prompt-conditioned precision guard might overfit a ` | ` What are the two reasons? What are the two reasons for overfitting a large prompt suite? What is th` |
| 5 | True | 1.0000 | 1.0000 | 25.1423 | 31.4737 | ` Also, explain in one sentence why higher precision can sometimes make a quantized replacement more ` | ` Also, explain in one sentence why higher precision can sometimes make a quantized replacement more ` |
| 6 | False | 0.8771 | 0.8436 | 21.2411 | 22.9008 | ` The experiment should include a control group and a test group, and the results should be analyzed ` | ` The experiment should include a control group and a test group, and the results should be analyzed ` |
| 7 | False | 0.3750 | 0.0843 | 29.0472 | 24.1757 | ` Also, explain what each term means. Use the example of a specific case where the local reconstructi` | ` Also, explain how the two are related to each other. Answer: Local reconstruction error is the erro` |
| 8 | False | 0.5887 | 0.1683 | 30.2067 | 27.6688 | ` Also, explain what each metric represents.  **A.** **Perplexity**   **B.** **Accuracy**   **C.** **` | ` Also, explain why these metrics are important for the system's performance.  **A.** **Perplexity** ` |
| 9 | True | 1.0000 | 1.0000 | 25.9994 | 31.1950 | ` The label should be in a formal tone, and include the following elements: 1) a title, 2) a descript` | ` The label should be in a formal tone, and include the following elements: 1) a title, 2) a descript` |
| 10 | False | 0.7849 | 0.2366 | 28.5749 | 27.7290 | ` What is the purpose of the KV-cache in the attention projection replacement? What is the purpose of` | ` What is the purpose of the KV-cache in the context of the attention projection replacement? What is` |
| 11 | True | 1.0000 | 1.0000 | 26.8721 | 25.4052 | ` Also, explain why layer 1 may need separate treatment in QKV replacement. Additionally, explain why` | ` Also, explain why layer 1 may need separate treatment in QKV replacement. Additionally, explain why` |

## Guardrail

This is a deterministic local text-similarity audit, not a semantic benchmark. It is useful for detecting output drift from fused QKV replacement, but it does not replace MMLU/GSM8K/IFEval-style evaluation.
