# ROUND135：Qwen3.5 第 23 层阶段 1 激活替换试验

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
任务：24 道 ROUND81 任务，4 个循环标签排列  
层：第 23 层，Format prompt 的 Answer 槽位前最后一个 prompt token

## 1. 干预设计

对每道任务先分别运行 Format、Full 和 Wrong prompt，得到第 23 层 prompt-end 激活：

\[
h_F,\quad h_{Full},\quad h_{Wrong}
\]

然后在 Format 条件的模型前向中替换目标位置：

- `baseline`：不替换；
- `full_source`：替换为 (h_{Full})；
- `wrong_source`：替换为 (h_{Wrong})；
- `random_equal_norm`：加入与 (h_{Wrong}-h_F) 等范数的随机方向。

每个干预都使用四种循环标签排列，最后映射回语义选项并聚合。

## 2. 结果

| 干预 | 正确数 | 准确率 |
|---|---:|---:|
| Baseline Format | 21/24 | 87.5% |
| Full source | 22/24 | 91.7% |
| Wrong source | 23/24 | 95.8% |
| Equal-norm random | 21/24 | 87.5% |

逐题相对 baseline：

| 干预 | 改善 | 退化 | 净变化 |
|---|---:|---:|---:|
| Full source | 2 | 1 | +1/24 = +4.2 pp |
| Wrong source | 2 | 0 | +2/24 = +8.3 pp |
| Equal-norm random | 0 | 0 | 0 |

Wrong source 干预在这个小样本上没有造成退化，随机等范数方向没有改变聚合决策。这使 Wrong−Format 方向成为值得扩大验证的因果候选。

## 3. 统计边界

24 道任务来自 6 个任务对，样本量仍然很小。按任务进行 bootstrap：

- Full source 净变化 4.2 pp，95% 区间约 [−8.3,+20.8] pp；
- Wrong source 净变化 8.3 pp，95% 区间约 [0,+20.8] pp；
- Random 净变化 0 pp。

区间不能证明稳定的总体因果效应。当前结果只说明干预位置和方向实现正确，并给出了扩大到 96 题的候选。

## 4. 下一步

在相同第 23 层和同一循环标签协议下运行全部 96 道任务。正式报告：

- Full source、Wrong source、Random 的逐题配对变化；
- 24 个任务对 bootstrap 区间；
- 干预前后 log-prob margin；
- 任务位置和条件分层结果。

如果 96 题中 Wrong source 仍然改善且随机方向不改善，才可以把它写成 Qwen3.5 阶段 1 的初步因果表征证据。若效应消失，则把 pilot 视为小样本波动。

原始结果：`outputs/round134_qwen35_patch`、`outputs/round134_qwen35_patch_guard.json`  
脚本：`sources/round134_cyclic_activation_patch.py`
