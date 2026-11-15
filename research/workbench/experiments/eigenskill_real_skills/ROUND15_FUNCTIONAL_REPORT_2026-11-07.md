# EigenSkill 第十五轮：Skill-Functional Representation Probe

本轮根据第十四轮评审，停止把 correct/wrong 隐藏状态差异直接称为能力方向，先建立行为层目标。对每个任务的完整候选答案计算平均条件 log-prob，并记录正确答案 margin 与预测准确率。

## 实验设置

- 模型：本地 Qwen3-0.6B 官方 BF16；
- 量化：无；
- 权重修改：无；
- 真实 Skills：`brainstorming`、`systematic-debugging`、`verification-before-completion`；
- 任务：24 个，三类各 8 个；
- 条件：`none`、`format-control`、`correct`、`wrong`；
- 每个任务使用原有四选一候选答案；
- 总记录：24 × 4 = 96；
- 评分：完整候选答案条件 log-prob、准确率、正确答案相对最强错误答案的 margin。

运行文件：

- [round15_functional.jsonl](./outputs/round15_functional.jsonl)
- [round15_functional.summary.json](./outputs/round15_functional.summary.json)
- [round15_functional_guard.json](./outputs/round15_functional_guard.json)
- [round15_functional_probe.py](../../round15_functional_probe.py)

GPU guard 返回码为 0，未终止；峰值显存约 6785 MiB / 8151 MiB。后续批量实验需要保留当前 option batch size 和显存 guard。

## 总体结果

| 条件 | n | 准确率 | 平均 margin |
|---|---:|---:|---:|
| none | 24 | 0.333 | -0.7041 |
| format-control | 24 | 0.417 | -0.6073 |
| correct | 24 | 0.417 | -0.1588 |
| wrong | 24 | 0.250 | -0.4841 |

`correct` 相对 `format-control` 的总平均 margin 提升约 0.4485；相对 `none` 提升约 0.5453。由于每类只有 8 个任务，这些差异只能作为管线验证和效应量初估，不能当作稳定的 Skill 能力结论。

## 按目标 Skill 分层

| 目标 Skill | 条件 | n | 准确率 | 平均 margin |
|---|---|---:|---:|---:|
| brainstorming | none | 8 | 0.250 | -0.8795 |
| brainstorming | format-control | 8 | 0.375 | -0.7793 |
| brainstorming | correct | 8 | 0.375 | -0.4569 |
| brainstorming | wrong | 8 | 0.250 | -0.4688 |
| systematic-debugging | none | 8 | 0.125 | -0.7560 |
| systematic-debugging | format-control | 8 | 0.250 | -0.6435 |
| systematic-debugging | correct | 8 | 0.250 | -0.4318 |
| systematic-debugging | wrong | 8 | 0.000 | -0.5954 |
| verification-before-completion | none | 8 | 0.625 | -0.4767 |
| verification-before-completion | format-control | 8 | 0.625 | -0.3992 |
| verification-before-completion | correct | 8 | 0.625 | 0.4123 |
| verification-before-completion | wrong | 8 | 0.500 | -0.3883 |

这个结果说明功能性指标比平均隐藏状态余弦更接近研究目标，但也显示任务基线差异很大。verification 任务在当前模型上最容易形成正 margin；planning 和 debugging 需要更多任务和更清晰的阶段标签，不能直接与 verification 的绝对值比较。

## 对大规模实验的修正

下一阶段不应把全部 Skill 文本和全部任务直接做无分层笛卡尔积。正式矩阵应包含：

1. Skill 元数据：来源、SHA256、类别、文本长度、重复/依赖关系；
2. 任务元数据：目标 Skill、任务域、阶段、正确候选、干扰项类型、难度；
3. 轻量行为筛选：对全部组合只保存准确率和 margin；
4. 隐藏状态采样：只对分层校准集、未见 Skill 集和有明显行为效应的组合保存；
5. 留出评估：按任务和 Skill 双重切分，不能只随机拆行；
6. 统计模型：报告任务级 bootstrap、Skill 级 bootstrap 和任务域分层结果。

第一批大规模运行建议为 100 个 Skill × 120 个客观任务 × 4 条件 = 48,000 个条件样本。通过显存和吞吐验证后，再扩展到 300–600 个 Skill 与 1,000–3,000 个任务。当前已有 616 个 Skill 的带 SHA256 清单，但还没有 1,000 个独立、可客观判分的任务，因此暂时不能把 24 个任务复制成“几千个任务”。

## 当前结论

本轮证明了从“隐藏状态相似性”切换到“行为敏感目标”是可行的。correct Skill 在当前 24 题上提高了总体 margin，但效应主要由 verification 子集贡献，planning/debugging 仍然不稳定。下一步应先扩大客观任务库和阶段标签，再研究哪些隐藏特征能够预测 `correct−format-control` 的 margin 增益，最后才进入跨任务因果干预。
