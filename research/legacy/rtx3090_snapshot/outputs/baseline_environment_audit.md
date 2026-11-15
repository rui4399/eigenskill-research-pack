# Baseline Environment Audit

This audit records whether public quantization baseline packages are
available in the current Python environment. It does not install
packages or mutate the environment.

## Python

- executable: `/home/dell/anaconda3/envs/zr3090/bin/python`
- version: `3.12.13 | packaged by conda-forge | (main, Mar  5 2026, 16:50:00) [GCC 14.3.0]`
- platform: `Linux-6.6.87.2-microsoft-standard-WSL2-x86_64-with-glibc2.35`

## Torch/CUDA

- torch available: `True`
- torch version: `2.7.1+cu128`
- cuda available: `True`
- cuda version: `12.8`
- devices: `['NVIDIA GeForce RTX 3090']`

## Baseline Packages

| package | available | version |
|---|---:|---|
| `auto_gptq` | False | `` |
| `autoawq` | False | `` |
| `awq` | False | `` |
| `llmcompressor` | False | `` |
| `optimum` | False | `` |
| `bitsandbytes` | False | `` |
| `gptqmodel` | False | `` |
| `transformers` | True | `5.12.1` |
| `torch` | True | `2.7.1+cu128` |
| `triton` | True | `3.3.1` |

## NVIDIA-SMI

```text
NVIDIA GeForce RTX 3090, 24576 MiB, 595.95
```

## Interpretation

If GPTQ/AWQ/SmoothQuant-style packages are unavailable, claims must stay
limited to the repository's fake-quant diagnostics until a pinned baseline
environment is installed and evaluated.
