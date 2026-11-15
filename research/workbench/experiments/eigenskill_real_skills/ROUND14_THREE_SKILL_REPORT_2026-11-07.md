# EigenSkill 第十四轮：三 Skill 共享表征验证

本轮将第三类真实 Skill `brainstorming` 纳入，修正了上一轮只筛选到 16 个任务的问题。最终使用 24 个任务：8 个 planning、8 个 debugging、8 个 verification；每个任务运行 `none / correct / wrong / format-control` 四个条件和三个阶段，共 288 条记录。

模型为本地 Qwen3-0.6B 官方 BF16，未量化、未使用 LoRA、未修改权重。GPU guard 返回码为 0，未终止，峰值显存 4587 MiB / 8151 MiB。

结果文件：

- [round14_full.jsonl](./outputs/round14_full.jsonl)
- [round14_full.hidden.pt](./outputs/round14_full.hidden.pt)
- [round14_full.summary.json](./outputs/round14_full.summary.json)
- [round14_full_guard.json](./outputs/round14_full_guard.json)

对每个任务使用：

```text
u_correct = h_correct - h_format
u_wrong = h_wrong - h_format
u_shared = (u_correct + u_wrong) / 2
u_specific = (u_correct - u_wrong) / 2
```

三个 Skill 的共享方向在不同 Skill 任务组之间仍有较高余弦：

| 阶段 | planning-debugging | planning-verification | debugging-verification |
|---|---:|---:|---:|
| 1 | 0.900 | 0.913 | 0.929 |
| 2 | 0.865 | 0.905 | 0.939 |
| 3 | 0.888 | 0.863 | 0.902 |

这说明三类不同 Skill 都可能诱导一部分共同的工作状态，但共同状态仍可能包含格式、证据组织和分阶段回答效应，不能直接命名为共享神经机制。

各任务组的平均共享方向范数和特异残差范数如下：

| 阶段 | 任务组 | 共享范数 | 特异残差范数 | 特异方向前后半任务余弦 |
|---|---|---:|---:|---:|
| 1 | planning | 13.803 | 4.277 | 0.078 |
| 1 | debugging | 14.869 | 4.048 | 0.280 |
| 1 | verification | 14.271 | 4.377 | 0.242 |
| 2 | planning | 15.008 | 4.276 | 0.048 |
| 2 | debugging | 13.893 | 3.929 | 0.458 |
| 2 | verification | 14.016 | 5.200 | 0.217 |
| 3 | planning | 11.802 | 3.409 | 0.250 |
| 3 | debugging | 12.262 | 3.612 | 0.035 |
| 3 | verification | 11.147 | 3.954 | -0.070 |

三类 Skill 的特异残差在任务前后半的复现度仍然很低，尤其是阶段 3。加入第三个 Skill 后，共享方向的跨组相似性增强了研究假设的可信度，但没有使特异方向达到因果干预所需的稳定性。

因此本轮仍不进行激活替换或权重编辑。当前证据支持“多个 Skill 共享一部分过程响应”的工作假设，但尚不能区分共享工作机制和共同提示结构、格式约束或语义长度效应。下一步需要加入明确阶段标签和阶段 log-prob margin，并在未见任务上做方向识别；只有特异方向在未见任务上稳定，才进入等 L2 目标/随机激活干预。
