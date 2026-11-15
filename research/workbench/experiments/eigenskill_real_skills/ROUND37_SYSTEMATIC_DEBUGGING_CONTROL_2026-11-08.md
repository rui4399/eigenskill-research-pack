# 第 37 轮：Systematic Debugging 控制分解

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B  
精度：BF16，无量化、无训练、无权重修改

## 1. 目的

第 36 轮显示，正确 Skill 相对格式控制的变化不能直接解释为 Skill 特异收益，因为错误 Skill 和 placebo 也会改变准确率。第 37 轮固定 `skill_a = systematic-debugging` 的 33 条外部化题目，比较八种参考条件：

- `none`
- `format-control`
- `full`：完整本地 `systematic-debugging` 文本的 450 token 片段
- `rules`：人工抽取的根因调查、单变量假设和验证规则
- `format-matched`：同样是结构化流程说明，但不包含 debugging 规则
- `paraphrase`：保持工作方法语义、改变措辞的改写版
- `wrong`：`verification-before-completion`
- `placebo`：本地 placebo 文本

每个模型得到 33 × 8 = 264 条记录，三模型共 792 条。所有模型统一最大输入长度 512、Skill 片段最多 450 token，以消除第 36 轮 Qwen2.5 使用不同长度的可比性问题。

## 2. 运行证据

三模型均完整跑通：

| 模型 | 记录数 | 显存峰值 | guard |
|---|---:|---:|---|
| Qwen3-0.6B | 264 | 3105/8151 MiB，38.1% | 通过 |
| Qwen2.5-1.5B-Instruct | 264 | 4852/8151 MiB，59.5% | 通过 |
| Qwen3.5-0.8B | 264 | 4002/8151 MiB，49.1% | 通过 |

原始结果：

- `outputs/round37_qwen3_06.jsonl`
- `outputs/round37_qwen25_15.jsonl`
- `outputs/round37_qwen35_08.jsonl`
- 对应的 `round37_*_guard.json`

## 3. 准确率

| 条件 | Qwen3-0.6B | Qwen2.5-1.5B | Qwen3.5-0.8B |
|---|---:|---:|---:|
| none | 39.4% | 39.4% | 63.6% |
| format-control | 33.3% | 33.3% | 66.7% |
| full | 90.9% | 66.7% | 72.7% |
| rules | 39.4% | 45.5% | 54.5% |
| format-matched | 42.4% | 45.5% | 63.6% |
| paraphrase | 45.5% | 48.5% | 63.6% |
| wrong | 66.7% | 69.7% | 66.7% |
| placebo | 75.8% | 63.6% | 81.8% |

## 4. 直接判断

### 4.1 完整 Skill 有效，但规则版没有复现

在三个模型上，`full` 都高于 `format-control`：

- Qwen3-0.6B：+57.6 pp
- Qwen2.5-1.5B：+33.3 pp
- Qwen3.5-0.8B：+6.1 pp

但 `rules` 只得到：

- Qwen3-0.6B：+6.1 pp
- Qwen2.5-1.5B：+12.1 pp
- Qwen3.5-0.8B：-12.1 pp

因此，当前结果不支持“把 Skill 压缩成少量规则即可保留完整收益”。完整文本可能包含规则版没有覆盖的上下文、范例、措辞或长度效应。

### 4.2 语义改写版也没有稳定复现完整收益

`paraphrase - format-control` 分别为 +12.1 pp、+15.2 pp 和 -3.0 pp；`format-matched - format-control` 分别为 +9.1 pp、+12.1 pp 和 -3.0 pp。两个控制版本都没有达到 `full` 的效果，且跨模型方向不完全一致。

### 4.3 错误 Skill 和 placebo 很高，阻止因果归因

`wrong` 分别为 66.7%、69.7%、66.7%；`placebo` 分别为 75.8%、63.6%、81.8%。在 Qwen3-0.6B 和 Qwen3.5-0.8B 上，placebo 高于 full。这意味着当前强烈的行为变化可能来自：

- 参考文本的长度与词汇分布；
- “先调查、再验证”这类普遍方法性文本，而非指定 Skill 的规则；
- 选项评分对某些文本上下文的偏置；
- 本题库的正确选项与文本风格之间存在可利用的相关性。

所以这一轮不能把 `full` 的高准确率称为 systematic-debugging 的特异能力增益。

## 5. 对隐藏状态和权重编辑的决定

第 37 轮没有进入逐题隐藏状态预测，也没有进行激活替换或权重编辑。理由是行为层的控制分解尚未通过：`full`、`rules`、`paraphrase`、`wrong` 和 `placebo` 之间的变化不符合稳定的 Skill 特异模式。

目前最强的结论是：完整 Skill 文本能改变真实预训练模型在这批题上的决策，但这种改变尚未被证明来自其中可抽取的具体工作规则，更没有证据表明存在可直接编辑的固定权重方向。

## 6. 需要修正的实验设计

本轮还暴露了两个需要在下一轮修正的地方：

1. 题目本身仍是强制四选一，模型可能利用选项语言或参考文本的表面统计特征；下一轮应加入答案位置重新随机化的独立副本，并同时报告逐题 margin。
2. `full`、`rules`、`paraphrase` 和 placebo 的文本长度与词汇分布仍未严格匹配；下一轮应构造 token 数匹配、句法结构匹配的 paired controls，并在同一题上进行成对比较。

## 7. 下一步

暂时不做权重编辑。第 38 轮应改成真正的成对控制：

- 每个任务生成 A/B 两个等义选项排列，正确答案位置在副本间反转；
- 对完整 Skill、规则版、格式版、placebo 进行 token 数和段落结构匹配；
- 记录完整选项的 margin，而不是只看 argmax 正确率；
- 对任务族做成对 bootstrap，并预先规定 `rules - format-matched` 的复现阈值；
- 只有规则版在三个模型、未见任务族和答案位置反转后仍保持正向，才提取逐题隐藏状态。

第 37 轮的结果把研究问题进一步从“哪个 Skill 方向可编辑”收窄到“参考文本是否在剥离表面统计因素后仍具有可重复的规则特异效应”。

