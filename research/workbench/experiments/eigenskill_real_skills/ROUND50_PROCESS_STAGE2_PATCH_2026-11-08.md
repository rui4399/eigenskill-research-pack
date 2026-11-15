# 第50轮：执行阶段连续 token 过程干预

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
阶段：第二阶段“下一步诊断或验证动作”

## 1. 实验目的

R48–R49 表明问题文本末尾的连续 span 在未见任务上没有产生可泛化的行为变化。第50轮把干预对象移到生成过程：

1. 模型先生成事实观察阶段；
2. 模型根据事实生成下一步动作阶段；
3. 在 format-control 的第三阶段上下文中，把完整 Skill 条件的第二阶段回答末尾连续隐藏状态替换进去；
4. 用最终选项的 log-prob margin 和离散预测评估。

目标是检验“Skill 作用依赖执行阶段状态”这一假设。

## 2. 设置

- 8 个 R48 全新 Relevant 原始任务，每题使用 shift-0 变体；
- 条件生成：format-control、完整 `systematic-debugging`、错误 `verification-before-completion`；
- 干预层：第11层；
- 过程 span：第二阶段回答末尾连续 4 个 token；
- 对照：无替换 baseline 和等范数随机过程 span；
- 共 24 条结果记录；
- GPU guard 通过，显存峰值约 2380 MiB / 8151 MiB。

## 3. 结果

| 干预 | 正确率 | 平均 margin | 相对 baseline 的预测变化 |
|---|---:|---:|---:|
| baseline format | 87.5% | 0.29 | — |
| full stage2 source | 87.5% | 0.39 | 0/8 |
| random equal norm | 100.0% | 0.36 | 1/8 |

完整 Skill 的过程 span 替换让平均 margin 上升约 0.10，但没有改变任何最终预测。随机过程 span 平均 margin 上升约 0.07，并把 1 个原本错误的答案修正为正确。

## 4. 当前解释

这轮没有得到过程级 Skill-specific 离散行为效应。完整 Skill 的过程隐藏状态可能影响了模型对选项的软偏好，但在 8 个任务上没有超过随机过程方向的行为变化。由于样本很小，不能据此证明过程干预无效；当前只能把它作为协议可运行和候选方向未被支持的结果。

这轮也暴露出一个重要测量原则：过程级干预必须同时报告 margin 和最终预测。只看 margin 会把随机方向造成的软扰动误认为机制作用。

## 5. 下一步

下一轮扩展到 R48 的全部 8 个 Relevant 原始任务的四个位置变体，并保留完全相同的阶段生成协议；如果目标过程 span 仍不能超过随机 span，就再加入 Irrelevant 条件。只有在任务级和位置级都出现目标方向特异效应，才继续扩展到第二个模型。

## 6. 可复核文件

- 结果：[round50_process_patch.jsonl](outputs/round50_process_patch.jsonl)
- GPU guard：[round50_process_patch_guard.json](outputs/round50_process_patch_guard.json)
- 脚本：[round50_process_stage2_patch.py](../../round50_process_stage2_patch.py)
