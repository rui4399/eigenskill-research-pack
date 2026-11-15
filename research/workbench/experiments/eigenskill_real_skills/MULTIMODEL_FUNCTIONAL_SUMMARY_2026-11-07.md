# EigenSkill 多模型功能性横向阶段总结

本阶段把第十五轮从单模型扩展到多模型，使用同一批 10 个真实 Skill、24 个客观任务和 `format-control / skill` 两个条件。所有有效批次均为 BF16、无量化、无 LoRA、无权重修改；Skill 由 SHA256 追踪。

## 已完成模型

| 模型 | 条件 | n | accuracy | mean margin | 峰值显存 |
|---|---|---:|---:|---:|---:|
| Qwen3-0.6B | format-control | 240 | 0.417 | -0.6082 | 约 3.8 GiB |
| Qwen3-0.6B | skill | 240 | 0.292 | -0.5818 | 约 3.8 GiB |
| Qwen2.5-1.5B | format-control | 240 | 0.292 | -0.6246 | 约 6.1 GiB |
| Qwen2.5-1.5B | skill | 240 | 0.342 | -0.5756 | 约 6.1 GiB |
| Qwen3.5-0.8B | format-control | 240 | 0.333 | -0.4514 | 约 5.0 GiB |
| Qwen3.5-0.8B | skill | 240 | 0.317 | -0.4880 | 约 5.0 GiB |

`skill - format-control` 的平均 margin 差异为：

- Qwen3-0.6B：+0.0264；
- Qwen2.5-1.5B：+0.0490；
- Qwen3.5-0.8B：-0.0366。

三个模型对相同 Skill 条件的平均响应方向已经不一致。当前不能把 Skill 效应简化为模型规模单调关系；模型架构、指令微调和任务域都需要进入后续模型。

## Qwen3-1.7B

Qwen3-1.7B 的 10 × 24 批次被 GPU guard 终止，峰值 7516 MiB / 8151 MiB，超过 0.90 阈值。这是显存限制，不是有效的行为负结果。下一步使用 5 个 Skill、8 个任务、`max_length=512` 进行受控小批次比较。

## 结果文件

- [Qwen3-0.6B 结果](./outputs/large10x24.jsonl)
- [Qwen3-0.6B guard](./outputs/large10x24_guard.json)
- [Qwen2.5-1.5B 结果](./outputs/qwen25_15_large10.jsonl)
- [Qwen2.5-1.5B 汇总](./outputs/qwen25_15_large10.summary.json)
- [Qwen2.5-1.5B guard](./outputs/qwen25_15_large10_guard.json)
- [Qwen3.5-0.8B 结果](./outputs/qwen35_08_large10.jsonl)
- [Qwen3.5-0.8B 汇总](./outputs/qwen35_08_large10.summary.json)
- [Qwen3.5-0.8B guard](./outputs/qwen35_08_large10_guard.json)

## 解释边界

这些是 10 个 Skill、24 个任务的行为筛选结果。它们说明多模型比较管线已经可运行，也说明 Skill 条件相对格式控制的 margin 变化具有模型依赖性。由于任务和 Skill 数量仍然有限，不能据此得出模型规模或架构的总体结论。

下一阶段先完成 Qwen3-1.7B 小批次，然后用相同有效 Skill 子集做模型级和 Skill 级 bootstrap；再将 10 个 Skill 扩展到 50 个，最后扩展到 100、300 和 600 个。隐藏状态只对行为效应稳定且跨模型可复现的 Skill–任务组合提取，以避免显存和磁盘被无效笛卡尔积占满。
