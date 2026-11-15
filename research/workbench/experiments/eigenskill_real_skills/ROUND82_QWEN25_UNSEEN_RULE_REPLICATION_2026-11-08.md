# 第82轮：Qwen2.5 独立短规则复现

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct，BF16，无量化、无训练、无权重修改  
任务：全新构造的 24 个 Relevant 任务对，四个选项排列，共 96 个排列任务  
条件：`format-control`、`rules-only`、`length-control`、`structure-control`、`full`、`wrong`

## 1. 实验目的

第76轮在 12 个难任务对上观察到 Qwen2.5 的 rules-only 正向候选，本轮使用完全不同的 24 个任务对进行独立复现。任务继续要求证据收集、最小复现、假设区分和完成前验证，但题面、选项和场景全部重新构造。

## 2. 结果

| 条件 | 正确率 | 相对 format-control |
|---|---:|---:|
| format-control | 67.7% | — |
| rules-only | **84.4%** | **+16.7 pp** |
| length-control | 38.5% | −29.2 pp |
| structure-control | 39.6% | −28.1 pp |
| full | 37.5% | −30.2 pp |
| wrong | 39.6% | −28.1 pp |

逐位置的 format-control 正确率为 83.3%、58.3%、54.2%、75.0%；rules-only 为 91.7%、75.0%、79.2%、91.7%。规则摘要在四个位置上都高于格式控制，方向没有只集中在一个选项位置。

## 3. 任务对 bootstrap

以 24 个原始任务对为 bootstrap 单位，20,000 次重采样：

| 条件 | 相对 format-control 的估计 | 95% CI |
|---|---:|---:|
| rules-only | **+16.7 pp** | **[+3.1, +31.2]** |
| length-control | −29.2 pp | [−48.9, −9.4] |
| structure-control | −28.1 pp | [−45.8, −10.4] |
| full | −30.2 pp | [−44.8, −14.6] |
| wrong | −28.1 pp | [−43.8, −11.5] |

当前这批独立任务上，rules-only 的任务对 bootstrap 区间不跨 0。这是目前 EigenSkill 最强的行为层正向复现候选。

## 4. 解释边界

本轮仍然不能直接证明：

- 规则摘要在一般任务上普遍提升能力；
- Qwen2.5 内部存在某个固定 debugging 方向；
- Qwen2.5 的权重可以沿该方向安全编辑；
- +16.7 pp 不是任务构造分布与模型预训练分布的偶然匹配。

但与第76轮的 +8.3 pp 合并看，Qwen2.5 在两批独立难 Relevant 任务上都呈现正向 rules-only 信号，而 Qwen3/Qwen3.5 在第一批任务上分别为 −4.2 和 −2.1 pp。这已经足以进入下一阶段：同一独立任务池上的三模型行为对照和短规则 hidden-state 采集。

## 5. 下一步

在 R81 的 24 个新任务对上运行 Qwen3-0.6B 和 Qwen3.5-0.8B：

1. 复核 Qwen2.5 的正效应是否具有模型特异性；
2. 计算三模型 × 24 任务对的交互残差；
3. 对最强模型差异收集 rules-only、format-control、structure-control hidden state；
4. 以任务对留出预测作为进入激活干预的门槛。

## 6. 可复核文件

- 任务：[round81_unseen_relevant_four_positions.json](outputs/round81_unseen_relevant_four_positions.json)
- 行为：[round81_qwen25_unseen_behavior.jsonl](outputs/round81_qwen25_unseen_behavior.jsonl)
- bootstrap：[round81_qwen25_unseen_bootstrap.json](outputs/round81_qwen25_unseen_bootstrap.json)
- GPU guard：`outputs/round81_qwen25_unseen_behavior_guard.json`
- 任务生成脚本：[build_round81_unseen_relevant.py](../../build_round81_unseen_relevant.py)
- 分析脚本：[analyze_control_bootstrap.py](../../analyze_control_bootstrap.py)
