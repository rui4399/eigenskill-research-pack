# Real-System Sweep Summary

All rows are produced by local scripts on the current machine. Speedups below 1.0 mean the low-bit path is slower than the baseline.

## Triton GPU Mixed GEMM

| rows | cols | batch | high_every | compression vs FP16 | rowwise ms | grouped ms | torch FP16 ms | grouped/FP16 | grouped/rowwise | grouped rel-L2 | max VRAM MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2048 | 1024 | 1 | 16 | 3.7034 | 0.040472 | 0.036308 | 0.013220 | 0.3641 | 1.1147 | 0.1363 | 2440 |
| 2048 | 1024 | 4 | 16 | 3.7034 | 0.037376 | 0.078730 | 0.014488 | 0.1840 | 0.4747 | 0.1381 | 2437 |
| 2048 | 1024 | 16 | 16 | 3.7034 | 0.117310 | 0.119435 | 0.012194 | 0.1021 | 0.9822 | 0.1373 | 2430 |
| 2048 | 1024 | 16 | 8 | 3.5009 | 0.117657 | 0.043845 | 0.049066 | 1.1191 | 2.6835 | 0.1327 | 2431 |
| 3072 | 1024 | 8 | 16 | 3.7034 | 0.092084 | 0.036103 | 0.012174 | 0.3372 | 2.5506 | 0.1376 | 2438 |
| 1024 | 3072 | 8 | 16 | 3.7441 | 0.054985 | 0.037169 | 0.019259 | 0.5181 | 1.4793 | 0.1491 | 2442 |

## C++ ESMP Runtime

| module file | rows | cols | avg bits | compression vs FP32 | full ms | active rows | selected ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| model__layers__0__self_attn__q_proj.esmp | 2048 | 1024 | 4.0000 | 7.6413 | 5.899142 | 64 | 0.191975 |
| model__layers__0__self_attn__v_proj.esmp | 1024 | 1024 | 8.0000 | 3.9082 | 4.572032 | 64 | 0.275073 |
| model__layers__0__mlp__gate_proj.esmp | 3072 | 1024 | 4.0000 | 7.6415 | 8.934952 | 64 | 0.179472 |
| model__layers__0__mlp__down_proj.esmp | 1024 | 3072 | 8.0000 | 3.9689 | 13.873275 | 64 | 0.921986 |
| model__layers__10__self_attn__q_proj.esmp | 2048 | 1024 | 4.0000 | 7.6413 | 5.822524 | 64 | 0.182129 |
| model__layers__10__mlp__gate_proj.esmp | 3072 | 1024 | 4.0000 | 7.6415 | 8.998893 | 64 | 0.183239 |

## Interpretation Guardrails

- Triton grouped kernels measure packed-storage execution, but are still prototype kernels, not fused transformer runtime.
- ESMP C++ runtime numbers are CPU module-level GEMV numbers, not end-to-end LLM token latency.
- These results are valid evidence for systems bottleneck analysis and follow-up kernel design, not yet a SOTA quantization claim.
