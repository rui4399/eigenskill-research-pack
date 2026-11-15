# Layer-20 V Prompt-Conditioned Row-Group Sweep

Date: `2026-06-06T00:02:25+00:00`
Model: `Qwen/Qwen3-0.6B`
Base summary: `outputs/real_system_packer_2026-06-05/qwen3_0p6b_layers017_qkv8_guard/pack_summary.json`
Module: `model.layers.20.self_attn.v_proj`
Layers evaluated: `1,7,20`
Group size: `128`

## Results

| group(s) | rows | exact | edit | prefix | speed | package compression | guard peak MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0+1+2+3+4+5+6 | `0:128,128:256,256:384,384:512,512:640,640:768,768:896` | 4 / 6 | 0.8923 | 0.8457 | 0.7253x | 6.7465x | 3554 |
| 0+1+2+4+5+6+7 | `0:128,128:256,256:384,512:640,640:768,768:896,896:1024` | 6 / 6 | 1.0000 | 1.0000 | 0.9314x | 6.7465x | 3554 |

## Interpretation

- Best exact/prefix candidate: group(s) `0+1+2+4+5+6+7` rows `0:128,128:256,256:384,512:640,640:768,768:896,896:1024` with `6/6` exact and prefix `1.0000`.
- Highest prefix candidate: group(s) `0+1+2+4+5+6+7` rows `0:128,128:256,256:384,512:640,640:768,768:896,896:1024` with prefix `1.0000`.
- This sweep is prompt-conditioned: each row group or group combination is selected by measured generation behavior on the fixed prompt suite, not by local reconstruction error alone.
