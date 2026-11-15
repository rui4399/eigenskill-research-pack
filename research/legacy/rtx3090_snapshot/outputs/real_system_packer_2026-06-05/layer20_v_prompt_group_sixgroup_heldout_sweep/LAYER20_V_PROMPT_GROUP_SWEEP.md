# Layer-20 V Prompt-Conditioned Row-Group Sweep

Date: `2026-06-06T00:54:55+00:00`
Model: `Qwen/Qwen3-0.6B`
Base summary: `outputs/real_system_packer_2026-06-05/qwen3_0p6b_layers017_qkv8_guard/pack_summary.json`
Module: `model.layers.20.self_attn.v_proj`
Layers evaluated: `1,7,20`
Group size: `128`
Prompt file: `outputs/real_system_packer_2026-06-05/heldout_prompt_suite_v1.txt`

## Results

| group(s) | rows | exact | edit | prefix | speed | package compression | guard peak MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0+1+2+4+5+6 | `0:128,128:256,256:384,512:640,640:768,768:896` | 9 / 12 | 0.8456 | 0.7725 | 0.9520x | 6.7478x | 3555 |
| 0+1+3+4+5+6 | `0:128,128:256,384:512,512:640,640:768,768:896` | 7 / 12 | 0.8252 | 0.6949 | 0.9597x | 6.7478x | 3558 |
| 0+1+4+5+6+7 | `0:128,128:256,512:640,640:768,768:896,896:1024` | 8 / 12 | 0.8855 | 0.7777 | 0.9146x | 6.7478x | 3554 |
| 0+2+3+4+5+6 | `0:128,256:384,384:512,512:640,640:768,768:896` | 11 / 12 | 0.9398 | 0.9172 | 0.9720x | 6.7478x | 3554 |
| 0+2+4+5+6+7 | `0:128,256:384,512:640,640:768,768:896,896:1024` | 10 / 12 | 0.9058 | 0.8553 | 0.9793x | 6.7478x | 3558 |
| 0+3+4+5+6+7 | `0:128,384:512,512:640,640:768,768:896,896:1024` | 9 / 12 | 0.9054 | 0.8413 | 0.9778x | 6.7478x | 3560 |

## Interpretation

- Best exact/prefix candidate: group(s) `0+2+3+4+5+6` rows `0:128,256:384,384:512,512:640,640:768,768:896` with `11/12` exact and prefix `0.9172`.
- Highest prefix candidate: group(s) `0+2+3+4+5+6` rows `0:128,256:384,384:512,512:640,640:768,768:896` with prefix `0.9172`.
- This sweep is prompt-conditioned: each row group or group combination is selected by measured generation behavior on the fixed prompt suite, not by local reconstruction error alone.
