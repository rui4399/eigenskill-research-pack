# Layer-20 V Prompt-Conditioned Row-Group Sweep

Date: `2026-06-05T23:38:27+00:00`
Model: `Qwen/Qwen3-0.6B`
Base summary: `outputs/real_system_packer_2026-06-05/qwen3_0p6b_layers017_qkv8_guard/pack_summary.json`
Module: `model.layers.20.self_attn.v_proj`
Layers evaluated: `1,7,20`
Group size: `128`

## Results

| group(s) | rows | exact | edit | prefix | speed | package compression | guard peak MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0+4 | `0:128,512:640` | 2 / 6 | 0.7373 | 0.5875 | 0.6961x | 6.7528x | 3558 |
| 0+4+5 | `0:128,512:640,640:768` | 2 / 6 | 0.7380 | 0.6100 | 0.7066x | 6.7515x | 3553 |
| 0+4+5+6 | `0:128,512:640,640:768,768:896` | 4 / 6 | 0.8476 | 0.7418 | 0.8819x | 6.7503x | 3559 |
| 0+4+6 | `0:128,512:640,768:896` | 3 / 6 | 0.7617 | 0.6263 | 1.0772x | 6.7515x | 3552 |
| 0+6 | `0:128,768:896` | 1 / 6 | 0.6639 | 0.4753 | 0.9710x | 6.7528x | 3553 |
| 4+5+6 | `512:640,640:768,768:896` | 2 / 6 | 0.7322 | 0.5875 | 0.8802x | 6.7515x | 3558 |
| 4+6 | `512:640,768:896` | 2 / 6 | 0.7322 | 0.5875 | 0.9384x | 6.7528x | 3553 |

## Interpretation

- Best exact/prefix candidate: group(s) `0+4+5+6` rows `0:128,512:640,640:768,768:896` with `4/6` exact and prefix `0.7418`.
- Highest prefix candidate: group(s) `0+4+5+6` rows `0:128,512:640,640:768,768:896` with prefix `0.7418`.
- This sweep is prompt-conditioned: each row group or group combination is selected by measured generation behavior on the fixed prompt suite, not by local reconstruction error alone.
