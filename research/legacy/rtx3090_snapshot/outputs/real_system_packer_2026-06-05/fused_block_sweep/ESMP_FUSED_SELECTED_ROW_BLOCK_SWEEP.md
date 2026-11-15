# ESMP Fused Selected-Row Block Sweep

Scope: Qwen3-0.6B QKV layers `0,1,7,13,20,27`, batches `1,12,64`, selected rows/module `16,64,256`, warmup/iters `6/50`.

## Summary

| block | cases | median ms | p90 ms | median speedup vs separate | median speedup vs dense full | median speedup vs dense selected | wins vs separate | wins vs dense full | best separate speedup | guard peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 16x8x64 | 54 | 0.089609 | 0.179356 | 2.1915 | 0.3085 | 0.2411 | 49 | 0 | 4.5981 | 0.4422 |
| 16x16x64 | 54 | 0.089134 | 0.192695 | 2.3663 | 0.2566 | 0.2727 | 49 | 1 | 8.6306 | 0.4419 |
| 32x8x64 | 54 | 0.096588 | 0.185130 | 2.3360 | 0.2487 | 0.2443 | 50 | 3 | 6.0195 | 0.4424 |
| 32x16x64 | 54 | 0.085364 | 0.198827 | 2.4239 | 0.2966 | 0.2416 | 52 | 1 | 7.4816 | 0.4419 |
| 64x16x128 | 54 | 0.084398 | 0.169557 | 2.3766 | 0.3081 | 0.2412 | 51 | 0 | 5.7732 | 0.4420 |

## Takeaways

- Best median speedup vs per-module Triton selected: `32x16x64` at `2.4239x` median, `7.4816x` best-case.
- Best median speedup vs dense full concat: `16x8x64` at `0.3085x` median.
- All configs remained below the 90% VRAM cap.
- This sweep is for launch/tiling evidence only; dense concat remains the median baseline to beat for a stronger system claim.

## Files

Each config has `.json`, `.jsonl`, `.csv`, `.md`, `.log`, and `_gpu_guard.json` files in this directory.
