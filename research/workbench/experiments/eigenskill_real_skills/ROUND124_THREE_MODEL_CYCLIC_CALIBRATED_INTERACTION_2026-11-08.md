# ROUND124：三模型循环标签校准后的模型 × Skill 交互

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct、Qwen3-0.6B、Qwen3.5-0.8B，均为 BF16、无量化、无训练、无权重修改  
任务：ROUND81 全部 96 道 Relevant 任务，4 个答案位置  
当前阶段：三阶段协议中的阶段 1，证据收集选择

## 1. 统一测量协议

每道任务使用四种循环答案标签排列：`ABCD`、`BCDA`、`CDAB`、`DABC`。模型分别评分四个标签，分数映射回语义选项后取平均。每个语义选项在四种排列中各处于一次 A/B/C/D，因此直接字母位置偏置被抵消到一阶。

每个模型均包含：

- Format-control：无 Skill 内容，只要求完成阶段任务；
- Full：真实 `systematic-debugging`；
- Wrong：真实 `verification-before-completion`。

## 2. 三模型结果

| 模型 | Format | Full | Wrong | Full−Format | Wrong−Format | Full−Wrong |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3.5-0.8B | 75/96 = 78.1% | 90/96 = 93.8% | 93/96 = 96.9% | +15.6 pp | +18.8 pp | −3.1 pp |
| Qwen3-0.6B | 93/96 = 96.9% | 89/96 = 92.7% | 84/96 = 87.5% | −4.2 pp | −9.4 pp | +5.2 pp |
| Qwen2.5-1.5B | 93/96 = 96.9% | 93/96 = 96.9% | 85/96 = 88.5% | 0.0 pp | −8.3 pp | +8.3 pp |

任务对 bootstrap 的 Full−Format 区间：

- Qwen3.5：+15.6 pp，95% CI [+6.2,+27.1]；
- Qwen3：−4.2 pp，95% CI [−8.3,−1.0]；
- Qwen2.5：0.0 pp，95% CI [−3.1,+3.1]。

任务对 bootstrap 的 Wrong−Format 区间：

- Qwen3.5：+18.8 pp，95% CI [+9.4,+29.2]；
- Qwen3：−9.4 pp，95% CI [−15.6,−4.2]；
- Qwen2.5：−8.3 pp，95% CI [−14.6,−2.1]。

## 3. 当前最重要的交互现象

Qwen3.5 与另外两个模型对 Wrong Skill 的响应方向不同：

- Qwen3.5：Full 和 Wrong 都高于 Format，且 Wrong 比 Full 高 3.1 pp；
- Qwen3：Full 高于 Wrong 5.2 pp；
- Qwen2.5：Full 高于 Wrong 8.3 pp。

这构成一个行为层面的模型 × 参考 Skill 交互候选。它比未校准的字母准确率更可信，因为三模型使用同一任务集、同一真实 Skill 文本、同一循环标签协议。

## 4. 能够得到的限定结论

1. 模型对同一参考 Skill 的响应不同，且差异不只体现在绝对准确率。
2. Qwen3 与 Qwen2.5 对错误 Skill 的损害较明显，而 Qwen3.5 的错误 Skill 反而带来正收益。
3. `systematic-debugging` 的 Full−Wrong 差异在 Qwen3/Qwen2.5 为正，在 Qwen3.5 为负。
4. 这仍然不是机制证据。当前结果可能由模型的格式处理、参考文本利用方式或任务难度共同造成。

## 5. 下一轮解释性设计

下一轮不直接改权重，先在阶段 1 采集与校准协议一致的隐藏状态，比较：

1. Full−Format、Wrong−Format 的逐题行为变化；
2. 隐藏状态能否预测哪一道题因 Full 或 Wrong 而改变；
3. Qwen3/Qwen2.5 与 Qwen3.5 的 Full−Wrong 方向差异是否已有内部表征对应；
4. 在独立任务对上进行 pair-level LOO 和随机置换检验。

只有当隐藏状态预测超出输入长度、选项位置和置信度等基线，才对 Full/Wrong 差异做阶段 1 激活替换。

原始结果：

- `outputs/round120_qwen35_cyclic96.json`
- `outputs/round122_qwen3_cyclic96.json`
- `outputs/round123_qwen25_cyclic96.json`

Guard 记录分别为对应的 `*_guard.json` 文件。
