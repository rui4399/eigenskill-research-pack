# EigenSkill 第十二轮：Skill 执行过程表征探针

## 研究问题

当模型按照 `systematic-debugging` 或 `verification-before-completion` 的规则完成多步骤任务时，是否出现随执行阶段变化、并且对正确行为有选择性的内部表征？

本轮不训练、不量化、不修改模型权重。只有在激活级干预显示稳定选择性之后，才考虑重新设计权重编辑。

## 模型与 Skills

- Qwen3-0.6B，BF16，先做快速扫描。
- Qwen3-1.7B，BF16，只复核在 0.6B 上通过预注册判据的结果。
- `systematic-debugging/SKILL.md`。
- `verification-before-completion/SKILL.md`。

## 任务结构

每个任务拆成三个阶段，并分别记录模型输出和阶段状态：

1. 观察：复述已知事实、错误信息和当前证据。
2. 定位或计划：提出下一步可验证行动，并说明它要区分的假设。
3. 验证：根据新证据判断修复是否成立，并给出可支持的结论。

每个任务提供四种条件：无 Skill、正确 Skill、等长无关 Skill、格式匹配但不包含有效流程的控制文本。每个任务另设一个“跳过当前阶段”的错误流程作为负对照。

任务按模板族切分，保证同一模板的不同措辞不会同时出现在 calibration 和 test。第一批使用 24 个任务：systematic-debugging 12 个，verification-before-completion 12 个；每类 6 个 calibration、6 个 test。

## 记录内容

每个阶段、每个层记录：

- 最后一 token 和阶段结束标记位置的隐藏状态；
- 正确步骤与错误步骤的完整选项条件 log-prob；
- 正确答案相对于最强错误答案的 margin：

```text
m_s(x,t) = log p(y* | x,s,t) - max_{y != y*} log p(y | x,s,t)
```

- 相关模块的输入激活、输出激活和输出差分；
- 若显存允许，记录该阶段 margin 对候选层激活的梯度方向；
- 当前阶段是否完成、最终任务是否成功、是否破坏后续阶段。

## 候选表征

不再只使用平均 `Skill - none` 方向。候选量包括：

```text
U_skill(l,t,x) = h_skill(l,t,x) - h_none(l,t,x)
U_behavior(l,t) = mean(h_correct - h_wrong | l,t)
U_margin(l,t) = Cov(h(l,t), m(l,t))
```

所有激活干预都按相同 L2 范数缩放。对权重模块若以后恢复编辑，还要同时报告：

```text
||Delta W||_F / ||W||_F
||Delta W h||_2 / ||W h||_2
behavior_delta
```

这样可以区分权重扰动大小、真实输入上的模块输出扰动和最终行为变化。

## 因果干预

在 test 任务上，只对一个阶段实施激活替换或加法干预，比较：

- 正确阶段表征；
- 同阶段的错误表征；
- 等 L2 随机方向；
- Placebo 阶段方向；
- 目标 Skill 方向。

判据是：目标阶段成功率和 margin 同时改善，后续阶段不显著退化，且改善超过随机和 Placebo 对照。只改变最终选项而没有改善阶段行为的结果，不算流程能力证据。

## 预注册的停止条件

若在 Qwen3-0.6B 的 test 集中，目标方向相对随机方向的阶段成功率差异绝对值小于 10 个百分点，或方向效果在两个阶段相反，则停止向权重编辑推进，先扩大任务族和执行记录。

若至少一个阶段在两个 Skill 上都出现同方向、可复现的选择性干预效果，再在 Qwen3-1.7B 上复核。

## 输出文件

- `round12_process_probe.jsonl`：逐任务、逐阶段原始记录。
- `round12_hidden_states.pt`：阶段隐藏状态。
- `round12_module_perturbations.json`：输入输出扰动范数。
- `round12_summary.json`：阶段指标、交互项和干预结果。
- `round12_report.md`：只报告预注册指标和证据边界。
