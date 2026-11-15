# ROUND105：过程级选择与阶段隐藏状态

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct，BF16，无量化，无训练，无权重修改  
任务：ROUND81 Relevant 任务中 24 个位置平衡任务  
真实 Skills：Superpowers `systematic-debugging` 与 `verification-before-completion`

## 1. 协议修正

上一版生成式过程协议要求模型输出 `FACTS:`、`NEXT:`、`VERIFY:`、`FINAL:` 标签，但 Qwen2.5 并不稳定遵守：Format 条件只有 15/24 道能解析最终标签，Wrong Skill 只有 1/24 道能解析。因此那一版只作为协议失败记录，不用于能力结论。

本轮改为可重复评分的三阶段四选一协议。每道题依次要求：

1. 选择最合适的事实与证据动作；
2. 在带入阶段 1 选择后，选择下一步诊断或验证动作；
3. 在带入前两个阶段选择后，选择完成前的验证动作。

每个阶段都用选项 token 的平均 log-prob 评分，并记录阶段末提示 token 的第 6、11、17、23 层 hidden state。

## 2. 阶段行为结果

| 条件 | 阶段 1 | 阶段 2 | 阶段 3 |
|---|---:|---:|---:|
| Format-control | 21/24 = 87.5% | 23/24 = 95.8% | 22/24 = 91.7% |
| Correct `systematic-debugging` | 21/24 = 87.5% | 22/24 = 91.7% | 22/24 = 91.7% |
| Wrong `verification-before-completion` | 20/24 = 83.3% | 21/24 = 87.5% | 22/24 = 91.7% |

正确 Skill 没有提升三阶段选择准确率。错误 Skill 在阶段 1 和阶段 2 各少 1 道题，阶段 3 与其他条件相同。当前样本量不足以把这两个下降解释为稳定的错误 Skill 影响。

## 3. 阶段隐藏状态

`full` 和 `wrong` 相对于格式控制的阶段末 hidden state 余弦均较高，且没有形成正确 Skill 特异性模式：

| 阶段 | 第 11 层 Full/Format | 第 11 层 Wrong/Format |
|---|---:|---:|
| 1 | 0.9774 | 0.9797 |
| 2 | 0.9752 | 0.9789 |
| 3 | 0.9750 | 0.9766 |

第 23 层的相似度较低，但 Full 与 Wrong 仍没有稳定分离：

| 阶段 | 第 23 层 Full/Format | 第 23 层 Wrong/Format |
|---|---:|---:|
| 1 | 0.7851 | 0.7964 |
| 2 | 0.8222 | 0.8218 |
| 3 | 0.7916 | 0.8084 |

这不能支持一个“systematic-debugging 阶段方向”。它只说明不同参考文本改变了阶段末状态，且这种改变在不同 Skill 之间并不具有明显特异性。

## 4. 与此前行为结果的关系

ROUND81 的静态最终选择实验中，Qwen2.5 的 `rules-only` 相对格式控制提升 16.7 pp；本轮把任务改成分阶段选择后，正确 Skill 没有提升阶段选择准确率。

这表明此前的增益可能依赖：

- 原始最终选择提示中的上下文布局；
- 规则文本对候选选项 log-prob 的整体影响；
- 阶段任务与静态题目的目标不完全相同；
- 24 道过程任务的难度和方差不足以复现 96 道静态任务的交互。

因此不能把静态题上的 +16.7 pp 直接解释为模型已经学会了更好的多步骤执行。

## 5. 下一步

下一轮需要扩大过程任务，而不是直接做激活替换：

1. 将 24 个任务扩展到至少 96 道，继续使用四个答案位置；
2. 为每个阶段设计独立的阶段答案和评分，而不是让同一最终 gold 贯穿三个阶段；
3. 同时记录阶段 1→2、阶段 2→3 的错误转移；
4. 加入 `format-control`、正确 Skill、错误 Skill 和结构控制；
5. 只有当某个阶段在独立任务上出现重复行为差异，再对该阶段做局部激活替换。

## 6. 可复核文件

- 修正后的过程脚本：[round104_process_choice_hidden.py](../round104_process_choice_hidden.py)
- 阶段行为：[round104_qwen25_process_choice.jsonl](outputs/round104_qwen25_process_choice.jsonl)
- 阶段隐藏状态：[round104_qwen25_process_choice.hidden.pt](outputs/round104_qwen25_process_choice.hidden.pt)
- 元数据：[round104_qwen25_process_choice.meta.json](outputs/round104_qwen25_process_choice.meta.json)
- Guard：[round104_qwen25_process_choice_guard.json](outputs/round104_qwen25_process_choice_guard.json)
- 旧生成式协议诊断：[round103_qwen25_process.jsonl](outputs/round103_qwen25_process.jsonl)
