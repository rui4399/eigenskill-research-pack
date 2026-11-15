# 第46轮：连续 8 token 激活替换

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
任务：第41轮独立留出集的 16 个 Relevant 原始任务 × 4 个位置变体

## 1. 动机

R43–R44 的单层单 token 替换没有改变任何预测。R45 又显示 Skill 条件差异会随执行阶段变化。因此第46轮把干预对象扩展为问题末尾连续 8 个 token，在第11层同时替换整段隐藏状态，并使用逐 token 等范数随机方向。

## 2. 结果

| 干预 | 正确率 | 相对 baseline | 预测变化 |
|---|---:|---:|---:|
| baseline format | 37.5% | 0.0 pp | — |
| format source span | 37.5% | 0.0 pp | 0/64 |
| full source span | 43.8% | +6.3 pp | 4/64 |
| random equal norm span | 39.1% | +1.6 pp | 1/64 |

`full_source_span` 的 4 个变化全部来自同一个原始任务的四个位置变体，四题都从错误变为正确，没有退化；随机方向只改变了其中一题。

## 3. 解释

这是目前第一次出现“目标连续 span 的行为变化超过单点替换”的候选信号。但它只由一个任务驱动，而且目标方向与随机方向的准确率差只有 4.7 个百分点。因此当前能说的是：

- 连续 token 注入比单 token 注入更可能触及选项决策边界；
- 四个位置变体同时修复同一原始任务，说明它不是简单的选项位置随机波动；
- 仍不能证明它是 `systematic-debugging` 特有方向，因为还没有在其他独立 Relevant 任务上复现。

## 4. 可复核文件

- 结果：`outputs/round46_multitoken.jsonl`
- GPU guard：`outputs/round46_multitoken_guard.json`
- 元数据：`outputs/round46_multitoken.meta.json`
- 脚本：`round46_multitoken_activation_patch.py`
