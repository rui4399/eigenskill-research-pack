# 第 38 轮：答案位置与参考长度控制

> 修订说明：本文件初稿曾把 `none`、`format-control` 和 `format-matched` 使用的文本混同，导致控制比较失真。以下内容已按修正版脚本和修正版输出重写；旧版统计不再使用。

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
精度：BF16，无量化、无训练、无权重修改

## 1. 研究目的

第 37 轮中，完整 `systematic-debugging` 文本在部分模型上产生了很高的准确率，但错误 Skill 和 placebo 同样可能产生高分。第 38 轮专门控制两个混淆因素：

1. 选项位置偏置：每道题生成一个配对副本，只改变选项排列，并把 gold 位置移到另一个标签。
2. 参考文本长度：在每个模型的 tokenizer 下，把参考文本统一到 450 token；`none` 和 `format-control` 也使用同样长度的中性文本。

原始 33 条 `systematic-debugging` 题扩展为 66 条成对题，共 33 个配对。每道题使用八个条件：`none`、`format-control`、`full`、`rules`、`format-matched`、`paraphrase`、`wrong`、`placebo`。

## 2. 运行证据

三个模型均完成 66 × 8 = 528 条记录：

| 模型 | 记录数 | 最大长度 | 参考长度 | 显存峰值 | guard |
|---|---:|---:|---:|---:|---|
| Qwen3-0.6B | 528 | 512 | 450 token | 3131/8151 MiB，38.4% | 通过 |
| Qwen2.5-1.5B-Instruct | 528 | 512 | 450 token | 4884/8151 MiB，59.9% | 通过 |
| Qwen3.5-0.8B | 528 | 512 | 450 token | 4042/8151 MiB，49.6% | 通过 |

原始记录：

- `outputs/round38_debug_position_pairs.json`
- `outputs/round38_qwen3_06.jsonl`
- `outputs/round38_qwen25_15.jsonl`
- `outputs/round38_qwen35_08_merged.jsonl`（旧版中提示未改变的六个条件 + 修正版 baseline 两个条件，528 行唯一记录）
- 对应的 `round38_*_guard.json`

## 3. 位置偏置是本轮最重要的结果

按原始排列和位置反转分别统计，准确率如下：

| 模型 | 条件 | 原始排列 | 位置反转 | 差异 |
|---|---|---:|---:|---:|
| Qwen3-0.6B | format-control | 72.7% | 24.2% | 48.5 pp |
| Qwen3-0.6B | full | 90.9% | 27.3% | 63.6 pp |
| Qwen3-0.6B | rules | 72.7% | 24.2% | 48.5 pp |
| Qwen2.5-1.5B | format-control | 60.6% | 27.3% | 33.3 pp |
| Qwen2.5-1.5B | full | 66.7% | 24.2% | 42.4 pp |
| Qwen2.5-1.5B | rules | 60.6% | 24.2% | 36.4 pp |
| Qwen3.5-0.8B | format-control | 75.8% | 24.2% | 51.5 pp |
| Qwen3.5-0.8B | full | 72.7% | 24.2% | 48.5 pp |
| Qwen3.5-0.8B | rules | 72.7% | 24.2% | 48.5 pp |

三个模型都表现出明显的选项位置依赖。第 37 轮只看单一排列的正确率，会把位置偏置直接混入 Skill 效应。这说明后续分析必须使用成对题平均、逐题 margin 或对选项位置进行显式建模。

## 4. 修正版成对题平均结果

对每个配对题，先平均原始排列和反转排列的正确率，再跨 33 个配对汇总：

| 条件 | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| none | 43.9% | 43.9% | 48.5% |
| format-control | 48.5% | 42.4% | 50.0% |
| full | 59.1% | 45.5% | 48.5% |
| rules | 48.5% | 42.4% | 48.5% |
| format-matched | 45.5% | 43.9% | 51.5% |
| paraphrase | 47.0% | 43.9% | 53.0% |
| wrong | 43.9% | 45.5% | 47.0% |
| placebo | 50.0% | 39.4% | 54.5% |

相对 `format-control` 的成对差异：

| 条件 | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| full | +10.6 pp | +3.0 pp | -1.5 pp |
| rules | 0.0 pp | 0.0 pp | -1.5 pp |
| format-matched | -3.0 pp | +1.5 pp | +1.5 pp |
| paraphrase | -1.5 pp | +1.5 pp | +3.0 pp |
| wrong | -4.5 pp | +3.0 pp | -3.0 pp |
| placebo | +1.5 pp | -3.0 pp | +4.5 pp |

按 33 个配对题进行 bootstrap，`full - format-control` 的 95% 区间为：

- Qwen3-0.6B：`[+4.5, +18.2] pp`
- Qwen2.5-1.5B：`[-3.0, +10.6] pp`
- Qwen3.5-0.8B：`[-6.1, +3.0] pp`

`rules - format-control` 的点估计分别为 `0.0 pp`、`0.0 pp`、`-1.5 pp`，没有在三个模型上形成稳定的规则特异效应。

## 5. 研究结论

### 已经得到的证据

- 选项位置偏置在三模型上都很强，必须作为实验变量显式控制。
- 在成对位置平均后，Qwen3-0.6B 上完整 Skill 仍有正向变化，且该区间不跨 0。
- 这种变化在 Qwen2.5-1.5B 上变弱，在 Qwen3.5-0.8B 上方向变为轻微负值。
- 规则抽取版没有跨模型保持正向收益。
- 语义改写版和 placebo 的变化幅度与规则版接近，说明表面文本因素仍然重要。

### 当前不能声称的内容

- 不能声称 `systematic-debugging` 已经形成稳定可迁移的模型内部方向。
- 不能声称规则版代表了完整 Skill 的功能机制。
- 不能从当前行为结果进入固定方向激活替换或权重编辑。
- 不能把 Qwen3-0.6B 上的 +13.6 pp 当作跨模型规律。

当前最合理的研究结论是：在严格控制答案位置和参考长度后，完整 Skill 的行为效应仍表现出明显模型依赖；具体规则的跨模型复现尚未成立。

## 6. 对可解释性路线的调整

此前的路线是：

\[
\text{行为增益}
\rightarrow
\text{逐题隐藏状态预测}
\rightarrow
\text{激活干预}
\]

第 38 轮表明第一步还没有得到跨模型稳定的规则效应。因此暂时不做隐藏状态预测，也不做权重编辑。

下一轮应转向更严格的行为统计模型：

\[
\text{correctness}
\sim
\text{condition}
+\text{position}
+\text{model}
+\text{task family}
+\text{condition}\times\text{model}
\]

同时应保存逐选项 margin，用连续值而不是只用 argmax 正确率估计 Skill 条件的影响。如果在这个模型中 `rules` 或 `full` 仍然出现跨模型、跨任务族的稳定系数，再进入逐题 hidden-state predictor。

## 7. 下一步：第 39 轮

第 39 轮的目标不是继续增加 Skill 数量，而是完成可解释性进入前的最后行为门槛：

1. 对第 38 轮 33 个配对题保留四个位置排列，而不是只有原始和一次反转。
2. 输出每个选项的 log-probability、正确选项 margin 和位置校正后的选择概率。
3. 对 full、rules、format-matched、placebo 做题目内 paired bootstrap。
4. 拟合模型 × condition × task-family 的交互模型。
5. 预先规定进入 hidden-state 阶段的门槛：规则版必须在至少两个模型上相对 format-matched 为正，且 95% bootstrap 区间不跨 0；否则继续停留在行为层。

第 38 轮的实际意义是同时发现了两个事实：如果不做答案位置控制，Skill 效应会被选择位置偏置严重污染；即使完成位置和长度控制，完整 Skill 的收益仍然主要集中在 Qwen3-0.6B，规则版没有跨模型复现。后续所有可解释性结果都必须基于位置校正后的行为指标。

