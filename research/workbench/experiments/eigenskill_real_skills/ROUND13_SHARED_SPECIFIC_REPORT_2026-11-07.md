# EigenSkill 第十三轮：共享与特异表征分离

日期：2026-11-07

本轮在 Qwen3-0.6B 官方本地 BF16 模型上增加 `format-control` 条件，检验前一轮观测到的共同方向究竟来自真实 Skills，还是来自统一的分阶段回答格式。

## 实验条件

- `none`：不提供 Skill 文本；
- `correct`：提供当前任务对应的真实 Skill；
- `wrong`：提供另一个真实 Skill；
- `format-control`：不提供 Skill 内容，只要求使用相同的三阶段结构化回答格式。

模型、任务、生成策略和隐藏状态提取方式与第十二轮保持一致。实际任务数为 16 个，包含 8 个 debugging 和 8 个 verification 任务；共得到 16 × 4 × 3 = 192 条阶段记录。模型仍为 BF16，无量化、无 LoRA、无权重修改。

## 文件与运行证据

- 过程结果：[round13_full.jsonl](./outputs/round13_full.jsonl)
- 隐藏状态：[round13_full.hidden.pt](./outputs/round13_full.hidden.pt)
- 汇总：[round13_full.summary.json](./outputs/round13_full.summary.json)
- GPU guard：[round13_full_guard.json](./outputs/round13_full_guard.json)
- 返回码：0
- guard 终止：否
- 峰值显存：4006 MiB / 8151 MiB
- dtype：`torch.bfloat16`
- `quantized`：`false`

## 格式效应

`none` 与 `format-control` 的逐任务隐藏状态余弦：

| 阶段 | 平均余弦 | 95% bootstrap CI |
|---|---:|---:|
| 1 | 0.964 | [0.951, 0.976] |
| 2 | 0.962 | [0.948, 0.974] |
| 3 | 0.952 | [0.941, 0.964] |

这说明统一的三阶段输出要求本身已经造成了明显的表征约束。若没有这个控制条件，容易把结构化回答效应误认为 Skill 机制。

`correct` 与 `format-control` 的逐任务余弦为 0.869、0.872、0.884；`wrong` 与 `format-control` 的逐任务余弦为 0.860、0.862、0.895。两种 Skill 都会进一步改变状态，但它们的变化不能直接解释成各自能力方向。

## 共享方向与特异残差

对每个任务和阶段定义：

```text
u_correct = h_correct - h_format
u_wrong   = h_wrong - h_format
u_shared  = (u_correct + u_wrong) / 2
u_specific = (u_correct - u_wrong) / 2
```

跨全部 16 个任务的结果：

| 阶段 | 共享方向平均范数 | 特异残差平均范数 | 特异残差与共享方向余弦 |
|---|---:|---:|---:|
| 1 | 18.42 | 10.16 | -0.013，CI [-0.138, 0.123] |
| 2 | 18.13 | 10.15 | -0.019，CI [-0.182, 0.150] |
| 3 | 16.25 | 9.01 | 0.065，CI [-0.085, 0.223] |

这里的特异残差范数并不等于已经发现了 Skill 专属机制。它只表示两个条件的隐藏状态差异；是否能跨任务复现、是否对应行为，仍需单独验证。

共享方向在 debugging 与 verification 两组任务之间的余弦为：

- 阶段 1：0.929；
- 阶段 2：0.939；
- 阶段 3：0.902。

这与共享工作机制假设相容，但也可能来自两个 Skill 都要求模型进行结构化、证据导向的回答。

## 特异方向的稳定性

将每个 Skill 的 8 个任务拆成前 4 个和后 4 个，比较两半的平均特异方向余弦：

| Skill 任务组 | 阶段 1 | 阶段 2 | 阶段 3 |
|---|---:|---:|---:|
| debugging | 0.280 | 0.458 | 0.035 |
| verification | 0.242 | 0.217 | -0.070 |

特异方向没有达到稳定复现标准，尤其在阶段 3 几乎没有跨任务一致性。当前不能把它用于激活替换，也不能据此声称已经分离出 debugging 或 verification 的功能子空间。

## 当前结论

第十三轮支持三点：

1. `format-control` 确实捕获了很大一部分通用结构化回答效应；
2. 去除格式基线后，两个真实 Skill 仍会产生额外隐藏状态变化；
3. 这些额外变化目前没有足够的跨任务稳定性，尚不能证明是可因果干预的 Skill 特异机制。

因此继续暂停激活替换、权重编辑和 Skill-aware 损失函数。当前最合理的下一步是增加任务数量和明确的阶段行为标签，随后在未见任务上测试特异方向识别能力。只有在特异方向跨任务稳定，并且能区分真实 Skill 与格式控制，才进入等 L2 目标/随机激活干预。

## 可复现命令

```powershell
wsl.exe bash -lc "python3 -u /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/sources/run_with_gpu_guard.py --out /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/round13_full_guard.json -- python3 -u /mnt/c/Users/18042/Documents/ChatGPT/skills/round12_process_probe.py --model /home/rui/models/Qwen3-0.6B --debug /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md --verify /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/verification-before-completion/SKILL.md --out /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/round13_full --limit 24 --layer 14"
```
