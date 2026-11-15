# 第45轮：多阶段执行过程隐藏轨迹

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
Skill：真实 `systematic-debugging` 与真实 `verification-before-completion`

## 1. 实验目的

R43–R44 的单层单 token 激活替换没有改变行为，因此本轮把对象改成执行过程。每个任务被拆成三个阶段：

1. 观察事实与证据；
2. 选择下一步诊断或验证动作；
3. 判断什么结果支持结论并给出最终选项。

对每个阶段分别生成回答，并保存第6、11、17、23层的阶段末隐藏状态。条件为 `format-control`、正确的 `systematic-debugging` 和错误的 `verification-before-completion`。

## 2. 实验规模与设置

- Qwen3.5-0.8B，BF16，CUDA，无量化。
- 第41轮独立留出集的 16 个 Relevant 原始任务，每个任务使用一个固定位置变体。
- 16 个任务 × 3 个条件 × 3 个阶段 = 144 条阶段记录。
- 每阶段最多生成 48 个 token。
- 使用 Qwen chat template，并设置 `enable_thinking=False`。
- GPU guard 通过，峰值显存约 4283 MiB / 8151 MiB。

## 3. 生成质量审计

全部 144 个阶段都有非空文本。最终阶段的选项字母解析覆盖率如下：

| 条件 | 最终阶段记录 | 可解析答案 | 解析覆盖率 |
|---|---:|---:|---:|
| format-control | 16 | 8 | 50.0% |
| full | 16 | 12 | 75.0% |
| wrong | 16 | 13 | 81.3% |

解析出的答案在这批受控任务上均与 gold 一致，但由于仍有 3–8 条记录没有稳定输出可解析的选项字母，不能把“解析子集 100% 正确”解释成条件间准确率结论。后续行为复现需要改成固定答案格式或使用选项 log-prob，而不是依赖自由生成文本解析。

## 4. 阶段隐藏状态结果

下面给出第11层的条件间平均余弦。它不是因果效应，只是同一任务、同一阶段的状态相似度。

| 阶段 | full vs format | wrong vs format | full vs wrong |
|---:|---:|---:|---:|
| 1：事实观察 | 0.845 | 0.867 | 0.873 |
| 2：下一步动作 | 0.872 | 0.832 | 0.870 |
| 3：验证结论 | 0.878 | 0.849 | 0.879 |

各条件在隐藏空间中仍然高度相似，但相似度会随执行阶段变化。第11层的 `full-vs-format` 从阶段1的 0.845 上升到阶段3的 0.878；`wrong-vs-format` 则从 0.867 降到 0.849 后回到 0.849 左右。其他层也没有出现可单独解释的清晰分离：

- 第6层的 full-vs-format 为 0.871、0.904、0.909；
- 第17层为 0.900、0.915、0.919；
- 第23层为 0.843、0.874、0.881。

这些结果支持“Skill 条件的表征差异依赖阶段”的研究假设，但没有证明差异是 `systematic-debugging` 的特异功能机制。错误 Skill 也会产生同量级的阶段状态变化，说明格式、上下文长度和结构化回答仍然是重要混杂因素。

## 5. 与前几轮的关系

- R42：隐藏标量特征最佳 AUC 0.706，低于行为 margin 基线 0.806。
- R43：第11层单点替换没有改变 64 个任务中的任何预测。
- R44：第6、11、17、23层单点替换仍没有改变任何预测。
- R45：阶段末状态显示了随阶段变化的条件差异，但还没有完成过程级因果干预。

因此，当前最稳妥的表述是：真实 Skill 会改变模型在多阶段任务中的生成轨迹，轨迹差异具有阶段结构；固定向量或单点激活替换尚未证明能够控制行为。

## 6. 下一步

下一轮先修复过程行为测量，再做因果实验：

1. 将最终答案改为单独的短答案回合，使用固定 `FINAL: A/B/C/D` 模板或选项 log-prob，消除自由文本截断。
2. 在同一批任务上保留三个阶段的上下文，分别记录完整阶段回答和末状态。
3. 构造阶段内 source-minus-format 方向，在同一阶段的多个连续 token 上做等范数替换，并与随机连续 token 方向比较。
4. 以四个位置变体和任务级留出作为验收条件。

只有当过程级目标方向在多个连续 token 上产生超过随机方向的行为变化，才进入更大的任务池和第二个模型；否则，论文主线应转向“模型–Skill–任务交互的可预测性”，把隐藏状态结果作为过程相关性证据，而不是可编辑机制证据。

## 7. 可复核文件

- 阶段记录：[round45_process_stages.jsonl](outputs/round45_process_stages.jsonl)
- 隐藏状态：[round45_process_stages.hidden.pt](outputs/round45_process_stages.hidden.pt)
- 分析：[round45_process_analysis.json](outputs/round45_process_analysis.json)
- GPU guard：[round45_process_stages_guard.json](outputs/round45_process_stages_guard.json)
- 采集脚本：[round45_process_stages.py](../../round45_process_stages.py)
- 分析脚本：[analyze_round45_process.py](../../analyze_round45_process.py)
