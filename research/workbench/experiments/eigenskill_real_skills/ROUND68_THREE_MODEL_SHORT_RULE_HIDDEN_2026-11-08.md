# 第68轮：三模型短规则摘要 hidden-state 横向复现

日期：2026-11-08  
模型：Qwen3-0.6B、Qwen2.5-1.5B、Qwen3.5-0.8B，均为 BF16，无量化、无训练、无权重修改  
任务：R48 新任务中的 8 个 Relevant 原始任务，四个选项排列，共 32 个排列任务/模型  
条件：`format-control`、`rules-only`、`structure-control`

## 1. 实验目的

第65轮只在 Qwen3.5-0.8B 上进行了短规则 hidden-state 探索。本轮将同一协议扩展到 Qwen3-0.6B 和 Qwen2.5-1.5B，检查以下现象是否具有模型间一致性：

1. `rules-only` 是否比 `structure-control` 更接近格式控制的内部状态；
2. 短规则摘要是否保持更高的行为正确率；
3. 是否存在跨模型一致的特殊层。

## 2. 运行规模与 GPU 状态

每个模型采集 32 个任务 × 3 个条件 = 96 组隐藏状态，覆盖 embedding 输出至模型最后一层。

| 模型 | hidden 组数 | 峰值显存 | guard |
|---|---:|---:|---|
| Qwen3-0.6B | 96 | 2294 MiB | 通过 |
| Qwen2.5-1.5B | 96 | 3893 MiB | 通过 |
| Qwen3.5-0.8B | 96 | 2374 MiB | 通过 |

## 3. Relevant 任务行为结果

| 模型 | format-control | rules-only | structure-control |
|---|---:|---:|---:|
| Qwen3-0.6B | 81.3% | 87.5% | 34.4% |
| Qwen2.5-1.5B | 81.3% | 87.5% | 40.6% |
| Qwen3.5-0.8B | 96.9% | 96.9% | 34.4% |

在这批 Relevant 任务上，两个较小模型的 `rules-only` 比格式基线高 6.2 pp；Qwen3.5-0.8B 与格式基线持平。三个模型的结构控制都大幅退化。

这支持短规则条件比长结构化参考更稳定的描述，但由于只有 8 个原始任务对，不能称为稳定的总体能力提升。

## 4. 第11层隐藏状态余弦

| 模型 | rules-only vs format | structure-control vs format | rules-only vs structure-control |
|---|---:|---:|---:|
| Qwen3-0.6B | 0.995 | 0.978 | 0.979 |
| Qwen2.5-1.5B | 0.992 | 0.979 | 0.986 |
| Qwen3.5-0.8B | 0.970 | 0.947 | 0.954 |

三个模型都满足：

\[
\cos(h_{\mathrm{rules}},h_{\mathrm{format}})
>
\cos(h_{\mathrm{structure}},h_{\mathrm{format}})
\]

但余弦差异在 Qwen3-0.6B 和 Qwen2.5-1.5B 中很小，在 Qwen3.5-0.8B 中稍大。它说明规则摘要没有把模型推入与长结构文本同样远的状态，却没有证明存在 Skill 专属方向。

## 5. 层级扫描

排除 embedding 层的平凡相似度后，`rules-only` 与格式控制的最低层级相似度位置不同：

| 模型 | 最低余弦层 | 最低余弦 |
|---|---:|---:|
| Qwen3-0.6B | 18 | 0.955 |
| Qwen2.5-1.5B | 18 | 0.971 |
| Qwen3.5-0.8B | 12 | 0.932 |

没有出现三个模型共享的单一特殊层。因此，本轮不支持“所有模型在固定层编码 systematic-debugging 规则”的说法。

## 6. 对 margin 的限制

三个模型的结构控制都出现了较高的原始 margin，但正确率明显较低。这再次说明不同参考文本会改变逐选项 log-prob 的标度。后续行为预测必须使用逐题正确性、条件内标准化 margin 或相对格式条件的变化，不能直接把跨条件原始 margin 当作置信度。

## 7. 本轮结论

### 可以暂时保留的结果

1. 短规则摘要在三个模型上都没有复现完整长 Skill 的大幅行为退化。
2. 短规则摘要的 hidden state 在第11层都比结构控制更接近格式控制。
3. 短规则与格式状态的相似度模式具有模型间一致的方向，但没有固定共同层。

### 仍然不能声称的结果

1. 不能说已经找到 systematic-debugging 的因果神经方向。
2. 不能把 hidden-state 余弦差异当作技能适配性证据。
3. 不能根据 32 个排列任务宣布短规则带来普遍能力提升。
4. 不能据此恢复权重编辑。

## 8. 下一步

下一轮把同一 hidden-state 协议扩展到 R48 的三种关系：Relevant、Irrelevant、Conflicting。分析对象从条件均值改为逐题留出预测：

\[
\Delta y_i = y_i(\mathrm{rules\text{-}only})-y_i(\mathrm{format})
\]

用隐藏状态差异、输入长度、位置和 baseline margin 预测 \(\Delta y_i\)。若只有 Relevant 任务中出现可复现的留出预测，而 Irrelevant/Conflicting 不出现，才有资格进一步做短规则条件下的多 token 激活干预。

## 9. 可复核文件

- Qwen3.5：[round65_qwen35_rules_hidden_analysis.json](outputs/round65_qwen35_rules_hidden_analysis.json)
- Qwen3：[round66_qwen3_rules_hidden_analysis.json](outputs/round66_qwen3_rules_hidden_analysis.json)
- Qwen2.5：[round67_qwen25_rules_hidden_analysis.json](outputs/round67_qwen25_rules_hidden_analysis.json)
- Qwen3.5 hidden：[round65_qwen35_rules_hidden.hidden.pt](outputs/round65_qwen35_rules_hidden.hidden.pt)
- Qwen3 hidden：[round66_qwen3_rules_hidden.hidden.pt](outputs/round66_qwen3_rules_hidden.hidden.pt)
- Qwen2.5 hidden：[round67_qwen25_rules_hidden.hidden.pt](outputs/round67_qwen25_rules_hidden.hidden.pt)
- 采集脚本：[round65_rules_hidden.py](../../round65_rules_hidden.py)
