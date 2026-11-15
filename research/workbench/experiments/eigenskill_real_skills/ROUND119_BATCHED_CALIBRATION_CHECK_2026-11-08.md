# ROUND119：标签排列校准的批量化复核

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化  

## 结果

ROUND117 使用逐标签前向得到 Qwen3.5 的排列平均语义预测。本轮把四个标签候选拆成 batch=2 的两次前向，降低了串行开销并避免 batch=4 的显存峰值。

在相同的 6 道任务子集、3 个条件上，批量版与慢速版完全一致：

| 条件 | 慢速版正确 | 批量版正确 | 预测完全一致 |
|---|---:|---:|---:|
| Format-control | 6/6 | 6/6 | 6/6 |
| Full Skill | 6/6 | 6/6 | 6/6 |
| Wrong Skill | 6/6 | 6/6 | 6/6 |

GPU guard 峰值显存：约 4777 MiB / 8151 MiB，未触发保护。

## 工程结论

批量化没有改变评分结果，并且将显存控制在可运行范围内。后续可以把该版本扩展到 96 道任务；仍然需要注意 24 种排列会使计算量扩大，应该先完成 96 题行为校准，再决定是否对全部阶段和全部模型进行隐藏状态采集。

结果：`outputs/round119_qwen35_perm_batch6.json`  
Guard：`outputs/round119_qwen35_perm_batch6_guard.json`  
脚本：`sources/round117_permutation_calibration.py`
