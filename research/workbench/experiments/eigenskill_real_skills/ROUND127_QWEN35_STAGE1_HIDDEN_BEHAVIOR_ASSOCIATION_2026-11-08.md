# ROUND127：Qwen3.5 阶段 1 隐藏状态与逐题行为变化

日期：2026-11-08  
模型：Qwen3.5-0.8B，BF16，无量化、无训练、无权重修改  
数据：ROUND125，96 道 Relevant 任务 × 3 条件 × 4 个循环标签排列

## 1. 表征构造

对每个任务和条件，在四种循环标签排列中提取 prompt 末端隐藏状态，并对排列平均。条件包括 Format-control、Full Skill 和 Wrong Skill。使用第 6、11、17、23 层。

逐题行为变化定义为：

\[
\Delta y_{Full}=y_{Full}-y_{Format},\qquad
\Delta y_{Wrong}=y_{Wrong}-y_{Format}
\]

其中 (y) 是循环标签校准后的阶段 1 语义选择是否正确。

## 2. 隐藏状态变化与行为变化的关联

| 层 | 特征 | 与 Full 行为变化 r / p | 与 Wrong 行为变化 r / p |
|---:|---|---:|---:|
| 6 | Full−Format 余弦 | −0.056 / .586 | −0.116 / .254 |
| 6 | Wrong−Format 范数 | +0.083 / .420 | +0.203 / .043 |
| 11 | Full−Format 余弦 | −0.153 / .135 | −0.183 / .069 |
| 11 | Wrong−Format 范数 | +0.166 / .102 | +0.327 / .001 |
| 17 | Full−Format 余弦 | −0.126 / .217 | −0.137 / .182 |
| 17 | Wrong−Format 范数 | +0.146 / .156 | +0.414 / <.001 |
| 23 | Full−Format 余弦 | −0.237 / .019 | −0.253 / .011 |
| 23 | Wrong−Format 范数 | +0.252 / .012 | +0.427 / <.001 |

置换检验使用 5000 次随机重排，当前 p 值尚未做多层、多特征的多重比较校正。

第 11、17、23 层的 Wrong−Format 变化范数与 Wrong 条件逐题行为变化呈递增相关。第 23 层 Full−Format 余弦和变化范数也出现较弱关联，但效应小于 Wrong 条件。

## 3. 任务对聚合检查

把 96 道任务按 24 个任务对聚合后，Wrong−Format 变化范数与 Wrong 行为变化的相关为：

- 第 11 层：(r=0.565)；
- 第 17 层：(r=0.550)；
- 第 23 层：(r=0.538)。

这说明关联不完全由单个位置变体造成，但任务对数量只有 24，仍属于探索性证据。

## 4. 解释边界

当前结果支持：Qwen3.5 中，错误 Skill 引起的隐藏状态变化幅度与错误 Skill 条件下哪些题目发生行为变化存在关系。

当前结果不支持：

1. 该隐藏状态变化就是某个可解释的 Skill 电路；
2. 变化范数具有因果作用；
3. `systematic-debugging` 规则本身已经被定位；
4. 可以直接用该方向做激活替换或权重编辑。

一个重要限制是，Wrong 条件本身在 Qwen3.5 上比 Format 更高，且 Wrong 文本可能包含通用的完成检查结构。因此，Wrong−Format 相关性可能反映“参考文本扰动强度与行为易感性”的关系，而不是错误 Skill 的功能机制。

## 5. 下一步

用相同的循环标签隐藏状态协议跑 Qwen3 与 Qwen2.5，重点检查：

- 行为层 Full−Wrong 方向相反时，隐藏状态变化是否也相反；
- Qwen3/Qwen2.5 的 Full−Format 和 Wrong−Format 哪一个更能预测逐题变化；
- 是否存在跨模型共享的层级预测特征；
- 在校正输入长度、答案位置和 log-prob margin 后，相关性是否仍然存在。

只有这些预测关系在独立模型和任务对上复现，才进入阶段 1 激活替换。

原始数据：`outputs/round125_qwen35_cyclic_hidden.jsonl`、`outputs/round125_qwen35_cyclic_hidden.hidden.pt`  
分析数据：`outputs/round126_qwen35_hidden_behavior_assoc.json`  
分析脚本：`sources/analyze_round125_hidden_behavior.py`
