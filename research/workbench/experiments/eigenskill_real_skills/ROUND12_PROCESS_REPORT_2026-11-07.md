# EigenSkill 第 12 轮过程表征实验报告

日期：2026-11-07

本轮在本地 Qwen3-0.6B 官方 BF16 模型上运行了三阶段过程采样。模型加载路径为 `/home/rui/models/Qwen3-0.6B`，未使用量化、LoRA 或权重修改。真实 Skill 对照使用本地 Superpowers v7.0.1 的 `systematic-debugging` 与 `verification-before-completion` 文本；文件 SHA256 已写入输出汇总。

## 实验对象

每个任务依次要求模型：

1. 列出观察到的事实与证据；
2. 给出下一步定位、诊断或验证动作及假设；
3. 说明什么结果支持结论，以及哪些内容仍未验证。

每个任务分别运行 `none`、`correct`、`wrong` 三种条件，并记录第 14 层最后位置的隐藏状态。当前任务清单实际包含 16 个任务（8 个 debugging、8 个 verification）；`--limit 24` 不能超过现有清单上限，因此最终为 16 × 3 × 3 = 144 条阶段记录。

## 运行证据

- 结果 JSONL：[round12_full.jsonl](./outputs/round12_full.jsonl)
- 隐藏状态：[round12_full.hidden.pt](./outputs/round12_full.hidden.pt)
- 汇总：[round12_full.summary.json](./outputs/round12_full.summary.json)
- GPU guard：[round12_full_guard.json](./outputs/round12_full_guard.json)
- 返回码：0
- 被显存或超时 guard 终止：否
- 峰值显存：4318 MiB / 8151 MiB
- dtype：`torch.bfloat16`
- `quantized`：`false`

## 主要统计

| 比较 | 阶段 1 | 阶段 2 | 阶段 3 |
|---|---:|---:|---:|
| correct 与 none 的逐任务隐藏状态余弦 | 0.875 | 0.888 | 0.895 |
| wrong 与 none 的逐任务隐藏状态余弦 | 0.856 | 0.865 | 0.904 |
| correct 与 wrong 的逐任务隐藏状态余弦 | 0.872 | 0.868 | 0.895 |
| correct 与 none 的变化方向 vs wrong 与 none 的变化方向 | 0.963 | 0.939 | 0.937 |

correct 条件内部阶段跃迁的余弦为：阶段 1→2 为 0.939，阶段 2→3 为 0.948。当前层的表征随阶段变化相对稳定，但正确 Skill 引起的变化方向与错误 Skill 引起的变化方向高度相似。

## 解释边界

这轮实验支持以下较弱结论：Skill 文本会改变多阶段任务中的隐藏状态，而且这种改变可以在多个任务和阶段中被观测到。它暂时不支持以下更强结论：第 14 层存在一个只对应正确 Skill 执行机制的固定或平均方向。

这里的 `wrong` 条件是另一个真实 Skill 文本，不是随机噪声；因此它是有语义内容的强对照。`correct−none` 与 `wrong−none` 的方向余弦接近 1，说明本轮更像是在测量 Skill 上下文带来的通用过程响应，或者测量了两个 Skill 都共有的“结构化回答”效应。

## 对激活替换的决定

按照预先设定的选择性判据，本轮先不把平均方向直接用于激活替换：在三个阶段，正确方向相对错误方向的余弦均高于 0.93，尚未达到可以把它称为 Skill 特异方向的证据标准。现在直接替换很可能重演此前“隐藏状态有差异、行为却没有特异性提升”的结果。

下一步应先补两个设计缺口：

1. 将每个阶段改成带明确可判分标签的结构化输出，报告阶段 margin，而不是只保存自由生成文本；
2. 增加 `format-control` 条件，把“任何 Skill 文本都会诱导结构化回答”的影响从 Skill 特异效应中分离出来。

只有在控制后仍出现阶段特异、Skill 特异的方向，才进入等 L2 激活替换，并同时报告目标方向与随机等范数方向的行为变化。

## 可复现命令

```powershell
wsl.exe bash -lc "python3 -u /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/sources/run_with_gpu_guard.py --out /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/round12_full_guard.json -- python3 -u /mnt/c/Users/18042/Documents/ChatGPT/skills/round12_process_probe.py --model /home/rui/models/Qwen3-0.6B --debug /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md --verify /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/verification-before-completion/SKILL.md --out /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/round12_full --limit 24 --layer 14"
```
