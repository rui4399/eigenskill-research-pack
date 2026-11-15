# 第43轮：Qwen3.5-0.8B 第11层激活替换

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化，无权重修改  
任务：第41轮独立留出集中的 16 个 Relevant 原始任务 × 4 个选项位置变体

## 1. 实验目的

第42轮的非因果扫描在第11层得到最高隐藏标量预测 AUC 0.706，但低于行为 margin 基线 AUC 0.806。第43轮直接检验第11层是否具有可观测的因果影响：

- 用完整 `systematic-debugging` Skill 条件的第11层问题末 token 隐藏状态，替换 format-control 条件同一位置的激活；
- 使用等范数随机方向作为 placebo；
- 保留无变化的 format-control 作为 baseline；
- 另外加入 format 自身激活替换，检查 hook 是否引入可见数值变化。

本轮共 64 个位置平衡任务、4 个干预条件、256 条结果记录。GPU guard 全程通过，显存峰值 3215 MiB / 8151 MiB。

## 2. 结果

| 干预 | 正确率 | 相对 baseline | 平均 margin | 预测标签变化 |
|---|---:|---:|---:|---:|
| baseline format | 37.5% | 0.0 pp | -0.18 | — |
| format source | 37.5% | 0.0 pp | -0.18 | 0/64 |
| full source | 37.5% | 0.0 pp | -0.19 | 0/64 |
| random equal norm | 37.5% | 0.0 pp | -0.19 | 0/64 |

相对于 baseline，`full_source` 的平均 margin 变化约为 −0.01，逐题最大绝对变化约 0.05；随机方向的最大绝对变化约 0.06。三种替换都没有改变最终选项预测。

## 3. 解释

在当前的注入位置、层和任务范围内，第42轮的第11层候选方向没有表现出可观测的行为因果作用。完整 Skill 与 format-control 的隐藏状态差异可能是：

1. 反映了上下文差异，但没有直接控制最终选项决策；
2. 需要在更早或更晚的 token、多个位置或多个层共同干预；
3. 被当前只替换一个 token 的操作稀释；
4. 也可能只是任务难度和输入格式变化留下的相关信号。

因此，本轮不支持“第11层单点 Skill 方向可以改变行为”，也不支持继续把该方向当作权重编辑的直接依据。随机 placebo 与目标替换都没有改变预测，说明本轮的干预效应没有超过干预噪声。

## 4. 方法边界

- 只有 16 个原始任务，四个位置变体用于控制选项位置，不能替代更多独立任务。
- 干预只作用于问题末 token 的第11层输出，不能排除多 token 或多层协同机制。
- 本轮只研究 Qwen3.5-0.8B 的 `systematic-debugging` Relevant 条件，不能外推到其他模型或 Skill。
- 这是激活替换实验，不是权重编辑实验；没有修改任何模型参数。

## 5. 下一步建议

继续扩大数据之前，先做一个机制定位检查：在同一 16 个任务上扫描第6、11、17、23层，并分别比较问题末 token、`Question:` 起始 token 和选项前最后一个 token；每个位置只做 source-versus-random 的等范数干预。这样可以区分“第11层不对”与“单 token 干预对象不对”。

只有当某个层和位置在目标方向上产生超过随机方向的、跨四个位置一致的预测变化，才值得扩展到更多独立任务。若全扫描仍为零，应停止这一类单点激活替换，把 EigenSkill 的机制对象转向多 token 的过程表征或纯行为层面的模型–Skill 适配预测。

## 6. 可复核文件

- 结果：`outputs/round43_qwen35_relevant_patch.jsonl`
- GPU guard：`outputs/round43_qwen35_relevant_patch_guard.json`
- 元数据：`outputs/round43_qwen35_relevant_patch.meta.json`
- 脚本：`round43_relevant_activation_patch.py`
