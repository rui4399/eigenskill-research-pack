# Layer-20 V Prompt-Conditioned Row-Group Sweep

Date: `2026-06-05T23:59:06+00:00`
Model: `Qwen/Qwen3-0.6B`
Base summary: `outputs/real_system_packer_2026-06-05/qwen3_0p6b_layers017_qkv8_guard/pack_summary.json`
Module: `model.layers.20.self_attn.v_proj`
Layers evaluated: `1,7,20`
Group size: `128`

## Results

| group(s) | rows | exact | edit | prefix | speed | package compression | guard peak MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0+1+2+4+5+6 | `0:128,128:256,256:384,512:640,640:768,768:896` | 5 / 6 | 0.9700 | 0.9612 | 0.9378x | 6.7478x | 3559 |
| 0+1+3+4+5+6 | `0:128,128:256,384:512,512:640,640:768,768:896` | 4 / 6 | 0.8519 | 0.7418 | 0.9482x | 6.7478x | 3552 |
| 0+1+4+5+6+7 | `0:128,128:256,512:640,640:768,768:896,896:1024` | 4 / 6 | 0.8476 | 0.7418 | 0.9427x | 6.7478x | 3554 |
| 0+2+3+4+5+6 | `0:128,256:384,384:512,512:640,640:768,768:896` | 3 / 6 | 0.8073 | 0.7391 | 1.0271x | 6.7478x | 3552 |
| 0+2+4+5+6+7 | `0:128,256:384,512:640,640:768,768:896,896:1024` | 3 / 6 | 0.8774 | 0.8286 | 0.9617x | 6.7478x | 3552 |
| 0+3+4+5+6+7 | `0:128,384:512,512:640,640:768,768:896,896:1024` | 3 / 6 | 0.7617 | 0.6263 | 0.8845x | 6.7478x | 3558 |

## Interpretation

- Best exact/prefix candidate: group(s) `0+1+2+4+5+6` rows `0:128,128:256,256:384,512:640,640:768,768:896` with `5/6` exact and prefix `0.9612`.
- Highest prefix candidate: group(s) `0+1+2+4+5+6` rows `0:128,128:256,256:384,512:640,640:768,768:896` with prefix `0.9612`.
- This sweep is prompt-conditioned: each row group or group combination is selected by measured generation behavior on the fixed prompt suite, not by local reconstruction error alone.
