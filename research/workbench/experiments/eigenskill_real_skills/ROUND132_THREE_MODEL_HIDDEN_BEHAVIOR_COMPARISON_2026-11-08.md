# ROUND132：三模型阶段 1 隐藏状态与行为变化对照

日期：2026-11-08  
模型：Qwen3.5-0.8B、Qwen3-0.6B、Qwen2.5-1.5B，BF16，无量化

## 1. 分析对象

三模型均使用同一批 96 道 Relevant 任务、同一真实 Skill 文本和同一四循环标签排列协议。每个任务条件保存第 6、11、17、23 层的 prompt-end 隐藏状态，并对四个排列平均。

行为标签是循环校准后的阶段 1 语义选择。隐藏状态分析使用：

- `Full−Format` 行为变化；
- `Wrong−Format` 行为变化；
- 对应条件的隐藏状态变化范数；
- 条件间隐藏状态余弦。

## 2. Wrong−Format 变化范数与 Wrong 行为变化

| 模型 | L6 | L11 | L17 | L23 |
|---|---:|---:|---:|---:|
| Qwen3.5-0.8B | +0.203, p=.043 | +0.327, p=.001 | +0.414, p<.001 | +0.427, p<.001 |
| Qwen3-0.6B | −0.211, p=.039 | −0.191, p=.064 | −0.200, p=.051 | −0.160, p=.110 |
| Qwen2.5-1.5B | +0.046, p=.657 | +0.124, p=.238 | +0.198, p=.055 | −0.102, p=.323 |

这里的 p 值是逐层、逐特征的 5000 次行为标签置换结果，尚未进行跨层和跨模型多重比较校正。

## 3. Full−Format 变化范数与 Full 行为变化

| 模型 | L6 | L11 | L17 | L23 |
|---|---:|---:|---:|---:|
| Qwen3.5-0.8B | +0.020, p=.853 | +0.166, p=.102 | +0.140, p=.173 | +0.237, p=.020 |
| Qwen3-0.6B | +0.007, p=.945 | −0.051, p=.605 | −0.016, p=.888 | −0.113, p=.275 |
| Qwen2.5-1.5B | −0.048, p=.645 | +0.031, p=.767 | +0.093, p=.376 | +0.050, p=.565 |

## 4. 当前解释

Qwen3.5 的 Wrong−Format 内部变化能够预测 Wrong 条件下的逐题行为变化，而 Qwen3 的方向相反，Qwen2.5 没有稳定复现。这与行为层 Full−Wrong 的模型依赖性一致，但还不能说明隐藏状态变化是 Skill 特异机制。

至少有三种解释仍然可能：

1. 不同模型对参考文本的利用方式不同；
2. 隐藏状态变化范数主要反映任务难度、答案置信度或输入长度；
3. 当前任务的“变化”标签太稀疏，相关性受到 96 道题和 24 个任务对的限制。

因此，本轮没有进行激活替换，也没有把某一层定义成 Skill 方向。

## 5. 下一步

增加留出预测基线：

- 选项 log-prob margin；
- 输入 token 长度；
- Format-control 隐藏状态范数；
- 答案位置和任务对固定效应。

进行 pair-level leave-one-pair-out，比较：

\[
\text{baseline}\quad vs.\quad\text{baseline}+\text{hidden change}
\]

只有隐藏状态特征在留出任务对上提高预测，并且至少在两个模型上方向稳定，才选择对应层进入激活替换。否则把当前结果作为模型依赖的相关性负结果，继续寻找更明确的因果对象。

原始隐藏状态：

- `outputs/round125_qwen35_cyclic_hidden.*`
- `outputs/round128_qwen3_cyclic_hidden.*`
- `outputs/round130_qwen25_cyclic_hidden.*`

关联分析：

- `outputs/round126_qwen35_hidden_behavior_assoc.json`
- `outputs/round129_qwen3_hidden_behavior_assoc.json`
- `outputs/round131_qwen25_hidden_behavior_assoc.json`
