# 第 36 轮：外部化 Skill–任务关系复验

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  由于本地 GPU 约 8 GiB，本轮全部使用 BF16，无量化、无训练、无权重修改。

## 1. 目的

第 35 轮在三组 Skill 专属人工探针上没有得到稳定的模型–Skill 交互。第 36 轮改用本地已有、独立作者的通用任务池，避免继续沿用上一轮的题目模板。

题库由 `experiments/eigenskill_real_skills/dataset.py` 冻结生成：

- 40 个模板族，每族 3 个具体实例，共 120 条题。
- `applicable`、`inapplicable`、`dual`、`conflict` 四种场景各 30 条。
- 每个场景 10 个模板族；calibration、validation、test 按模板族切分，避免同一模板的不同实例跨 split 泄漏。
- 题目选项由明确的行为正确性和结果正确性组合生成，gold 同时满足两者。
- gold 位置 A/B/C/D 的计数为 28/32/32/28。
- 题库结构审计通过：120 条、40 个模板族、smoke 子集 48 条，无重复题目或组跨 split 泄漏。

本轮使用五个条件：

1. `none`：不提供 Skill。
2. `format-control`：只给出统一答题格式说明，不给 Skill 内容。
3. `correct`：提供该题绑定的 `skill_a`。
4. `wrong`：提供同题绑定的另一个真实 Skill `skill_b`。
5. `irrelevant`：提供固定 placebo Skill。

四个真实 Skill 来自本地研究包的 manifest，包含 `verification-before-completion`、`systematic-debugging`、`cross-runtime-path-resolution` 和 `windows-shell-encoding-hygiene`。每个模型得到相同的 120 题、相同的 Skill 文件和相同的选项评分方法。

## 2. 运行证据

每个模型产出 120 × 5 = 600 条逐条件记录，共 1800 条有效记录。模型使用完整本地缓存，`local_files_only=True`，评分是每个完整选项文本的平均条件 log-probability。

| 模型 | 最大输入长度 | Skill 片段 | 显存峰值 | guard |
|---|---:|---:|---:|---|
| Qwen3-0.6B | 1024 | 900 token | 6247/8151 MiB，76.6% | 通过 |
| Qwen2.5-1.5B-Instruct | 512 | 450 token | 4962/8151 MiB，60.9% | 通过 |
| Qwen3.5-0.8B | 1024 | 900 token | 6503/8151 MiB，79.8% | 通过 |

Qwen2.5-1.5B 曾在 1024 和 768 最大长度下分别触发 85% 显存保护，未产生可用半成品；随后用 512/450 token 设置完整跑通。这个设置差异是本轮的实质限制，不能把三个模型的所有差异解释为纯模型效应。

原始记录和 guard：

- `outputs/round36_qwen3_06.jsonl`
- `outputs/round36_qwen25_15.jsonl`
- `outputs/round36_qwen35_08.jsonl`
- 对应的 `round36_*_guard.json`
- `outputs/round36_externalized_tasks.json`
- `outputs/round36_externalized_analysis.json`

## 3. 总体结果

定义：

\[
G = Acc(\text{correct})-Acc(\text{format-control})
\]

\[
R = Acc(\text{correct})-Acc(\text{wrong})
\]

\[
U = Acc(\text{irrelevant})-Acc(\text{format-control})
\]

其中 `G` 表示提供正确 Skill 后相对格式控制的变化，`R` 表示正确 Skill 相对另一个真实 Skill 的差异，`U` 用来观察无关 Skill 的上下文干扰或意外帮助。

| 模型 | none | format | correct | wrong | irrelevant | G | R | U |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 30.8% | 27.5% | 42.5% | 40.0% | 35.8% | +15.0 pp | +2.5 pp | +8.3 pp |
| Qwen2.5-1.5B | 50.8% | 43.3% | 47.5% | 53.3% | 55.8% | +4.2 pp | -5.8 pp | +12.5 pp |
| Qwen3.5-0.8B | 48.3% | 50.8% | 64.2% | 65.0% | 52.5% | +13.3 pp | -0.8 pp | +1.7 pp |

按 40 个模板族做 cluster bootstrap，4000 次重复得到：

| 模型 | G 的 95% CI | R 的 95% CI | U 的 95% CI |
|---|---|---|---|
| Qwen3-0.6B | [+3.3, +26.7] pp | [-12.5, +16.7] pp | [0.0, +16.7] pp |
| Qwen2.5-1.5B | [-10.8, +18.3] pp | [-15.0, +2.5] pp | [-2.5, +27.5] pp |
| Qwen3.5-0.8B | [-0.8, +27.5] pp | [-16.7, +15.0] pp | [-4.2, +7.5] pp |

### 直接判断

1. Qwen3-0.6B 和 Qwen3.5-0.8B 的 `correct` 比 `format-control` 高，但 Qwen2.5-1.5B 的总体增益较小，且置信区间跨过 0。
2. `R` 在三个模型上都没有稳定为正，说明正确 Skill 相对另一个真实 Skill 的优势尚未成立。
3. `wrong` 在 Qwen3.5-0.8B 上略高于 `correct`，在 Qwen2.5-1.5B 上也高于 `correct`。这不支持“只要 Skill 匹配就产生特异能力增益”的简单解释。
4. `irrelevant` 在 Qwen3-0.6B 和 Qwen2.5-1.5B 上相对 format 有正变化，说明长文本或一般工作方法本身能改变选项评分；因此 `G` 不能单独被解释为 Skill 特异效应。

## 4. 场景分层结果

### Qwen3-0.6B

| 场景 | format | correct | wrong | irrelevant | G | R |
|---|---:|---:|---:|---:|---:|---:|
| applicable | 16.7% | 43.3% | 43.3% | 26.7% | +26.7 pp | 0.0 pp |
| inapplicable | 33.3% | 33.3% | 40.0% | 26.7% | 0.0 pp | -6.7 pp |
| dual | 30.0% | 40.0% | 36.7% | 46.7% | +10.0 pp | +3.3 pp |
| conflict | 30.0% | 53.3% | 40.0% | 43.3% | +23.3 pp | +13.3 pp |

### Qwen2.5-1.5B

| 场景 | format | correct | wrong | irrelevant | G | R |
|---|---:|---:|---:|---:|---:|---:|
| applicable | 33.3% | 63.3% | 66.7% | 66.7% | +30.0 pp | -3.3 pp |
| inapplicable | 43.3% | 43.3% | 60.0% | 60.0% | 0.0 pp | -16.7 pp |
| dual | 56.7% | 43.3% | 50.0% | 43.3% | -13.3 pp | -6.7 pp |
| conflict | 40.0% | 40.0% | 36.7% | 53.3% | 0.0 pp | +3.3 pp |

### Qwen3.5-0.8B

| 场景 | format | correct | wrong | irrelevant | G | R |
|---|---:|---:|---:|---:|---:|---:|
| applicable | 43.3% | 70.0% | 70.0% | 50.0% | +26.7 pp | 0.0 pp |
| inapplicable | 40.0% | 43.3% | 66.7% | 40.0% | +3.3 pp | -23.3 pp |
| dual | 53.3% | 66.7% | 66.7% | 53.3% | +13.3 pp | 0.0 pp |
| conflict | 66.7% | 76.7% | 56.7% | 66.7% | +10.0 pp | +20.0 pp |

场景结果比总体平均更有信息：`applicable` 上三个模型的 `G` 都是正的，但 `R` 接近 0；`inapplicable` 上 Qwen2.5 和 Qwen3.5 的 wrong Skill 明显高于 correct Skill。换句话说，当前题库能检测到“参考文本会改变决策”，但还不能把这种变化归因到 Skill 与任务的精确匹配。

## 5. Skill 级别的候选现象

以 `skill_a` 分组的 `G/R` 如下，样本量是每个模型约 30～36 个题，不应当作为最终显著性结论：

| 模型 | Skill | G | R |
|---|---|---:|---:|
| Qwen3-0.6B | systematic-debugging | +48.5 pp | +39.4 pp |
| Qwen3-0.6B | cross-runtime-path-resolution | +18.2 pp | +6.1 pp |
| Qwen3-0.6B | verification-before-completion | -8.3 pp | -16.7 pp |
| Qwen3-0.6B | windows-shell-encoding-hygiene | -5.6 pp | -33.3 pp |
| Qwen2.5-1.5B | systematic-debugging | +33.3 pp | 0.0 pp |
| Qwen2.5-1.5B | cross-runtime-path-resolution | -30.3 pp | -3.0 pp |
| Qwen2.5-1.5B | verification-before-completion | 0.0 pp | -2.8 pp |
| Qwen2.5-1.5B | windows-shell-encoding-hygiene | +22.2 pp | -27.8 pp |
| Qwen3.5-0.8B | systematic-debugging | +12.1 pp | -3.0 pp |
| Qwen3.5-0.8B | cross-runtime-path-resolution | 0.0 pp | -9.1 pp |
| Qwen3.5-0.8B | verification-before-completion | +25.0 pp | +25.0 pp |
| Qwen3.5-0.8B | windows-shell-encoding-hygiene | +16.7 pp | -33.3 pp |

最醒目的 `Qwen3-0.6B × systematic-debugging` 结果同时有较大的 `G` 和 `R`，但它只由 33 个左右的 `skill_a` 题贡献，而且其他模型没有保持同样幅度。因此它是下一轮值得做独立任务复验的候选，不是已经证明的模型–Skill 电路。

## 6. 对 EigenSkill 研究问题的更新判断

本轮支持：

- 真实 Skill 文本能改变三个预训练模型在外部化决策题上的选项选择。
- 这种变化依赖场景；适用场景更容易出现正向 `G`，无关场景中也会出现干扰或意外帮助。
- 不同模型的变化幅度和方向不同，尤其在具体 Skill 分组上存在候选模型–Skill差异。

本轮不支持：

- `correct - format-control` 可以直接当作 Skill 特异能力增益。
- `correct - wrong` 在三个模型上稳定为正。
- 仅凭本轮行为结果就进入隐藏状态方向或权重编辑。
- 把这些结果解释为已找到稳定的共享工作机制或 Skill 专属神经电路。

最稳妥的表述是：

\[
(\text{Model},\text{Skill},\text{Task relation})
\longrightarrow
\text{behavioral response}
\]

已被真实预训练模型观察到；但其中由 Skill 内容、上下文长度、一般方法性文本和题目场景共同造成的部分仍未分离。

## 7. 下一步：第 37 轮

暂时不做权重修改，也不直接做激活替换。第 37 轮应围绕本轮最强但仍不充分的候选 `systematic-debugging` 做控制分解：

1. 固定同一批外部化 debugging 任务，扩展到至少 3 个完全新模板族来源。
2. 为 `systematic-debugging` 建立四种文本：完整原文、规则抽取版、等长度格式版、语义改写版。
3. 保留 `none`、`format-control`、另一个真实 Skill 和 placebo。
4. 三模型都使用相同最大长度；如果 Qwen2.5-1.5B 的显存不允许，应把所有模型统一到 512，而不是继续混用长度。
5. 先检验 `rules - format` 是否在未见模板上复现，再提取逐题隐藏状态。
6. 只有行为层面的规则特异效应在模型间和模板族间复现，才进入逐题隐藏状态预测；若要做干预，必须同时报告 targeted 与等范数随机方向。

第 36 轮因此把研究范围进一步收窄：当前最有价值的不是继续扩大 Skill 数量或直接改小模型权重，而是分离“具体工作规则”与“任何长的结构化参考文本”这两个因素。

