# EigenSkill：真实预训练模型与真实 Skills 的无量化实验总结

日期：2026-11-06  
环境：Windows + WSL2，NVIDIA RTX 5070 Laptop GPU（8151 MiB）  
运行时：Torch 2.12.0+cu130、Transformers 5.8.1、PEFT 0.19.1  
精度边界：本报告中的新实验均为 BF16 或 FP16；没有使用 int8、4-bit、GGUF 或其他量化。

## 1. 结论先行

这个方向**可以继续，但需要把问题拆成两层**：

1. **Skill 是否在模型内部形成可测的条件差异？** 可以。Qwen3-1.7B 的不同 Skill 条件产生稳定的隐藏状态差分；同一差分在校准任务的前后半段方向余弦仍约为 0.974–0.999。
2. **能否把 Skill 差分直接写进权重并得到 Skill 特异性能力？** 目前还不能。Qwen3-0.6B 上做的等范数投影编辑没有带来正向因果结果；移除目标方向反而使目标条件结果下降，放大目标方向也下降，而且 placebo 方向的影响相近。

因此，当前证据支持“Skill 会改变上下文条件下的计算状态”，不支持“已经找到一个可以直接写回权重的通用 Skill 方向”。360M 的 LoRA 适配有一个小规模正向信号，但样本量很小，且起点不是干净的远端基座，不能当作一般性证明。

## 2. 本地模型与实验覆盖

| 模型 | 本地 checkpoint | 精度 | 参数量 | 已完成实验 |
|---|---|---:|---:|---|
| SmolLM2-360M-Instruct 合并研究模型 | `D:\Desktop\量化\EigenSkill-Q\models\eigenskill-smollm2-360m-merged-fp16` | FP16 | 约 360M | 真实 Skill 兼容性筛选、LoRA 适配、隐藏状态探针 |
| Qwen2.5-1.5B-Instruct | `/home/rui/models/Qwen2.5-1.5B-Instruct` | BF16 | 1,543,714,304 | 120 题四条件行为代理基准 |
| Qwen3-0.6B | `/home/rui/models/Qwen3-0.6B` | BF16 | 596,049,920 | 120 题基准、隐藏状态、等范数方向、直接权重编辑、扩展 Skill 探针 |
| Qwen3-1.7B | `/home/rui/models/Qwen3-1.7B` | BF16 | 1,720,574,976 | 120 题基准、48 题隐藏状态稳定性与对比方向 |
| Qwen3.5-0.8B | `/home/rui/models/Qwen3.5-0.8B` | BF16 | 752,393,024 | 已成功加载，尚未跑 Skill 基准；作为下一步 MIT/WSP 对照模型 |

Qwen2.5、Qwen3-0.6B 和 Qwen3-1.7B 的基准均从官方本地预训练 checkpoint 加载，报告中的 `pretrained_checkpoint=true`、`quantized=false`，权重 dtype 为 `torch.bfloat16`。SmolLM2 条目是本地已有的 FP16 合并研究产物，来源边界单独记录在第 5 节。

## 3. 120 题真实 Skill 行为代理基准

### 3.1 基准设计

数据集由 120 个冻结的人工案例组成，分为 `applicable`、`inapplicable`、`dual`、`conflict` 四类，每个模型都使用相同题目和相同选项。每题有四个选项，分别记录：

- `behavior_correct`：是否选择了正确的行动；
- `outcome_correct`：是否记录了正确的结果状态；
- `joint_correct`：行动与结果都正确。

四种条件是：

- `none`：没有 Skill 文本；
- `primary`：只放入题目对应的真实 Skill A；
- `placebo`：放入长度匹配但与题目无关的真实 Skill 文本；
- `double`：同时放入真实 Skill A 与真实 Skill B。

这是一项**真实预训练 Transformer + 真实 Skill 文本的受控代理实验**，不是实时 Agent，也没有调用 MCP、执行代码或运行工具。因此结果只能说明模型在这个受控选择任务中的变化。

### 3.2 全量结果

表内为 `joint / behavior / outcome`，每个模型均为 120 题。

| 模型 | none | primary | placebo | double |
|---|---:|---:|---:|---:|
| Qwen2.5-1.5B | 25.0% / 80.8% / 37.5% | 20.0% / 59.2% / 41.7% | 28.3% / 76.7% / 43.3% | 17.5% / 60.0% / 30.0% |
| Qwen3-0.6B | 75.0% / 80.0% / 78.3% | 53.3% / 63.3% / 55.8% | 75.0% / 86.7% / 80.8% | 61.7% / 69.2% / 63.3% |
| Qwen3-1.7B | 45.8% / 58.3% / 65.0% | 45.8% / 65.8% / 56.7% | 44.2% / 65.8% / 48.3% | 56.7% / 72.5% / 63.3% |

按题目配对后的 `outcome` 差异：

- Qwen2.5-1.5B：`primary - none = +4.2` 个百分点，95% CI 为 `[-4.2, +12.5]`；行为正确率反而下降 21.7 个百分点。
- Qwen3-0.6B：`primary - none = -22.5` 个百分点，95% CI 为 `[-32.5, -12.5]`；`double - none = -15.0` 个百分点。
- Qwen3-1.7B：`primary - none = -8.3` 个百分点，95% CI 为 `[-17.5, 0]`；但行为正确率增加 7.5 个百分点。`double` 的行为正确率增加 14.2 个百分点，而 outcome 只下降 1.7 个百分点。

这三个模型共同显示一个值得保留的现象：Skill 文本更容易改变“行动风格或决策过程”代理指标，不能直接等同于最终结果正确率。Qwen3-1.7B 的 `double` 条件尤其像是“更遵守过程要求，但不一定提升最终状态判断”。Qwen3-0.6B 上 Skill 文本造成明显退化，说明不能把大模型上的行为变化简单外推到所有小模型。

### 3.3 360M 的小规模适配结果

在 SmolLM2-360M 本地 FP16 合并模型上，选择 `mcp-builder` 作为目标 Skill。此前的兼容性筛选中，`mcp-builder` 的 targeted-minus-random margin gap 为 `+0.21826`，高于 `algorithmic-art` 的 `-0.03125` 和 `brand-guidelines` 的 `-0.06250`。

随后用 25 个目标 Skill 工作流样本训练 LoRA，并使用 15 个目标留出题、8 个通用保留题：

| 条件 | 目标 Skill 留出 | 无 Skill | 错误 Skill | 通用保留 |
|---|---:|---:|---:|---:|
| 重建基座 | 2/15 | 5/15 | 3/15 | 2/8 |
| 目标 Skill，seed 123 | 7/15 | 4/15 | 4/15 | 2/8 |
| 目标 Skill，seed 321 | 6/15 | 4/15 | 4/15 | 2/8 |
| 同预算、无 Skill 文本对照 | 3/15 | 4/15 | 4/15 | 1/8 |

这是“Skill 内容可能参与定向适配”的初步信号，但证据弱于全量模型基准：样本只有 15 个目标留出题，且重建基座来自“旧合并模型减去旧 LoRA”的代数重建，不是本地已经核验过的干净远端原始 checkpoint。它可以指导下一轮设计，不能作为一般性能力迁移结论。

## 4. 隐藏状态与等范数干预

### 4.1 Qwen3-1.7B：状态差异稳定，但不是 Skill 专属方向

在 48 个 calibration 题上提取第 7、14、21 层的最后 token 隐藏状态，结果如下：

- `none` 与 `primary` 的平均隐藏状态余弦：第 7/14/21 层为 `0.928 / 0.897 / 0.907`；
- `none` 与 `placebo`：`0.932 / 0.923 / 0.920`；
- `none` 与 `double`：`0.909 / 0.874 / 0.899`；
- primary-minus-none 差分的前后半题 split-half cosine：`0.9966 / 0.9933 / 0.9740`；
- placebo-minus-none 差分的 split-half cosine：`0.9994 / 0.9972 / 0.9895`。

因此，Skill 条件确实让模型进入了稳定的条件状态，且双 Skill 变化更大。但 placebo 的差分同样稳定；第 14 层 primary 与 placebo 差分的余弦仍为 `0.8807`，第 21 层为 `0.6529`。这说明差分中混有“长参考文本、格式、注意力负荷和一般提示效应”，尚未分离出可直接归因于某个 Skill 的独立方向。

### 4.2 Qwen3-0.6B：扩展真实 Skill 的强制选择探针

本轮新增了四份公开仓库的真实 Skill 快照：Trail of Bits 的 audit-context-building 与 property-based-testing、Matt Pocock 的 diagnosing-bugs、OpenAI plugins 的 frontend-testing-debugging。它们的 SHA256 已写入 `sources/expanded_manifest.json`。

在 16 个手工任务（planning 8、debugging 8）上，使用完整选项条件 log-prob 评分，并把选项逐个送入 GPU 以降低峰值显存：

| 条件 | 总准确率 | planning | debugging |
|---|---:|---:|---:|
| none | 81.25% | 62.5% | 100% |
| single_first | 81.25% | 62.5% | 100% |
| single_second | 81.25% | 75.0% | 87.5% |
| pair_forward | 43.75% | 25.0% | 62.5% |
| pair_reverse | 43.75% | 25.0% | 62.5% |
| unrelated | 93.75% | 87.5% | 100% |

等范数隐藏状态干预没有显示目标方向优势。例如 planning 的 `single_first` 中，targeted accuracy 为 50%，随机等范数方向为 75%；pair_forward 中分别为 50% 和 75%。targeted 与 shuffled 方向余弦接近 0，debugging 条件则多为两者都 100%。这更像是任务和提示格式受到干扰，暂时不能称为 Skill 的因果方向。

### 4.3 Qwen3-0.6B：直接投影写权重

直接编辑只在内存中进行，原始 checkpoint 未修改。编辑目标为 MLP `down_proj`，方向来自真实 Skill 条件的 `primary - none` 差分、placebo 差分或等范数随机方向：

```text
W' = W + strength * u * (u^T W)
```

校准集为 48 题，validation 为 36 题。核心结果是 validation 的 primary outcome 与 none 的配对差：

| 变体 | 相对 Frobenius 改变量 | primary outcome | primary - none | 95% CI |
|---|---:|---:|---:|---:|
| base | 0 | 58.3% | -22.2 pp | [-41.7, -2.7] |
| primary remove，layer 14 | 4.02% | 52.8% | -25.0 pp | [-47.2, -2.8] |
| placebo remove，layer 14 | 3.59% | 58.3% | -19.4 pp | [-38.9, +2.8] |
| random remove，layer 14 | 3.08% | 58.3% | -22.2 pp | [-41.7, -2.7] |
| primary amplify 0.5，layer 14 | 2.01% | 61.1% | -27.8 pp | [-47.2, -11.1] |
| primary remove，layer 21 | 3.94% | 58.3% | -22.2 pp | [-41.7, 0.0] |

结论很明确：在这个设置下，移除或放大 `primary - none` 方向都没有产生 Skill 特异性正收益；随机方向和 placebo 方向也没有表现出可区分的因果作用。这个结果否定的是“简单投影编辑已经足够”的假设，不是否定所有直接编辑方法。

## 5. MIT/WSP 参考路线与边界

参考了 MIT 相关的 Weight-Space Programming 日志和公开的 Qwen3.5-0.8B 编辑模型。日志中的数学实验明确采用无梯度的一次性矩阵编辑，例如从多层 MLP 输出矩阵中减去一个方向投影；公开日志还记录了相对 Frobenius 改变量和公式误差。当前 Qwen3-0.6B 的编辑实现遵循了“无梯度、无训练、无量化、原始权重不覆盖”的边界，但目标方向来源换成了 Skill 条件差分，因此不能把两者当成同一个实验。

相关资料：

- [MIT/WSP 实验日志](https://github.com/RikiyaT/lm_understand-logs)
- [exp8 数学矩阵编辑说明](https://raw.githubusercontent.com/RikiyaT/lm_understand-logs/main/exp8_math/README.md)
- [公开的 Qwen3.5-0.8B WSP 编辑模型](https://huggingface.co/RikiyaT/Qwen3.5-0.8B-weight-space-programming)
- [Qwen3.5-0.8B 官方模型](https://huggingface.co/Qwen/Qwen3.5-0.8B)

Qwen3.5-0.8B 已在本机以 `Qwen3_5ForCausalLM`、752,393,024 个 BF16 参数成功加载，模型文件为完整非量化权重。它是下一步最合适的 WSP 对照对象，但本轮还没有把它的图文接口适配到文本 Skill 基准，因此不能把它列为已完成的 Skill 结果。

## 6. 证据边界

以下结论目前不能写成已经证明：

- 不能说模型已经“学会”了某个 Skill；目前主要是提示条件下的选择题代理和隐藏状态测量。
- 不能说隐藏状态差分就是 Skill 本体；placebo 差分同样稳定，且受长度、格式和注意力负荷影响。
- 不能说 Qwen3-0.6B 的直接编辑失败意味着 ROME、MEMIT 或 WSP 都不可行；当前只验证了一个低秩投影编辑族和有限层位。
- 不能把 SmolLM2-360M 的本地合并研究模型结果称为干净官方预训练基座结果。
- 不能把任何合成任务或手工代理题结果称为真实 MCP 工具调用成功率。

## 7. 下一步建议（按优先级）

### A. 先做 Qwen3.5-0.8B 的同基准对照

使用原始官方 Qwen3.5-0.8B 和公开 WSP 编辑模型，在同一组短文本任务上先测：

1. 原始模型的数学/循环类基线；
2. WSP 公开编辑模型的对应输出；
3. 原始模型上用 Skill 差分做一次投影编辑；
4. 编辑前后对 Skill 任务、placebo 任务和无关任务同时测量。

停止标准：如果只改变输出截断、格式遵循或固定模板，而没有在未见任务上保持收益，就不把结果称为能力写入。

### B. 从“方向投影”升级为受控的 ROME-style / ridge 直接编辑

下一轮应让编辑目标来自“正确选项 logit 与错误选项 logit 的差”，而不是只用隐藏状态平均差分。编辑仍然可以无梯度完成，但需要：

- calibration / validation / test 三段严格分离；
- primary、placebo、random 三种方向对照；
- 编辑后保留旧能力与无关 Skill 的测试；
- 至少两层、两种编辑强度和多 seed；
- 记录被编辑矩阵的相对范数、有效秩和输出变化。

优先在 Qwen3-0.6B 上快速扫参数，再在 Qwen3-1.7B 上只验证最有希望的一两个设置。不要直接对 1.7B 做大规模网格搜索，因为它的 BF16 全量推理峰值已经约 7.1 GiB。

### C. 把代理题扩展为真正的行为评估

至少增加三类未见测试：

1. 需要实际读取文件、执行命令、验证结果的工具任务；
2. 只改变表面主题、保持推理结构不变的迁移题；
3. 加入反 Skill、无关 Skill 和冲突 Skill，检查模型是否会机械跟随参考文本。

只有当“行动正确、结果正确、实际工具执行成功”同时改善，且 placebo 与随机方向没有同样改善，才值得继续讨论直接改权重的泛化性。

## 8. 复现实验入口

主要代码和结果：

- 基准数据：[dataset.py](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/dataset.py)
- 真实 Skill 基准：[run_real_skills.py](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/run_real_skills.py)
- 隐藏状态与选项探针：[skill_interaction_probe.py](C:/Users/18042/Documents/ChatGPT/skills/skill_interaction_probe.py)
- 直接权重编辑：[direct_skill_weight_edit.py](C:/Users/18042/Documents/ChatGPT/skills/direct_skill_weight_edit.py)
- 360M 适配报告：[skill_compatibility_weight_adaptation_report.md](C:/Users/18042/Documents/ChatGPT/skills/skill_compatibility_weight_adaptation_report.md)
- 扩展 Skill 清单：[expanded_manifest.json](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/sources/expanded_manifest.json)
- Qwen3-1.7B 全量结果：[summary.json](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/qwen3_17_full/summary.json)
- Qwen3-1.7B 隐藏状态分析：[hidden_analysis.json](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/qwen3_17_calibration_hidden/hidden_analysis.json)
- Qwen3-0.6B 直接编辑报告：[report.json](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/qwen3_06_direct_edit_validation/report.json)
- 扩展 Skill 探针结果：[qwen3_06_expanded_skill_probe_batch1_retry.json](C:/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills/outputs/qwen3_06_expanded_skill_probe_batch1_retry.json)

最终判断：**值得继续做，但下一步应该验证“因果编辑目标是否正确”和“真实工具行为是否改善”，而不是继续盲目增加模型数量或直接加大投影强度。**

## 9. 第十一轮前置修正：严格等 Frobenius 权重扰动

针对审查中指出的对照不公平问题，已修改 `direct_skill_weight_edit.py`，加入 `--target-relative-frobenius`。当设为 `0.04` 时，每个方向先按

```text
Delta W = epsilon * ||W||_F * D_u / ||D_u||_F
```

缩放，再写回 BF16 权重。新的 validation 运行使用 Qwen3-0.6B、48 题 calibration、36 题 validation，保护器返回码为 0，四个编辑变体的实际相对改变量均为约 4%。

| 等范数变体 | none outcome | primary outcome | primary - none | 95% CI |
|---|---:|---:|---:|---:|
| base | 80.6% | 58.3% | -22.2 pp | [-41.7, -2.7] |
| primary remove layer 14 | 77.8% | 52.8% | -25.0 pp | [-47.2, -2.8] |
| placebo remove layer 14 | 80.6% | 58.3% | -22.2 pp | [-41.7, -2.7] |
| random remove layer 14 | 77.8% | 58.3% | -19.4 pp | [-38.9, +2.8] |
| primary add layer 14 | 88.9% | 58.3% | -30.6 pp | [-50.0, -11.1] |

这次修正后，目标方向没有显示选择性收益。`primary add` 的目标条件绝对正确率与 base 相同，但 none 条件升到 88.9%，所以相对差距扩大；这正是“目标条件绝对变化”和“相对 Skill 优势”必须分开记录的例子。结果文件在 `outputs/qwen3_06_direct_edit_equal4/report.json`，运行保护记录在 `outputs/qwen3_06_direct_edit_equal4_guard.json`。
