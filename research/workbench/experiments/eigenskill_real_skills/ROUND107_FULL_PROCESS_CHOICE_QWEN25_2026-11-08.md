# ROUND107：Qwen2.5 全量三阶段过程选择

日期：2026-11-08  
模型：Qwen2.5-1.5B-Instruct，BF16，无量化，无训练，无权重修改  
任务：ROUND81 的全部 96 道 Relevant 任务，包含 4 个答案位置  
条件：Format-control、真实 `systematic-debugging`、真实 `verification-before-completion`

## 1. 协议

每道任务按三个阶段顺序处理。每个阶段都使用四选一 log-prob，而不是依赖自由生成文本的格式遵循：

1. 选择最合适的事实和证据动作；
2. 在带入阶段 1 选择后，选择下一步诊断或验证动作；
3. 在带入前两个阶段选择后，选择完成前的验证动作。

每个阶段记录阶段末提示 token 的第 6、11、17、23 层 hidden state。总计 864 条阶段记录和 864 组隐藏状态，GPU guard 通过，峰值显存约 5418 MiB。

## 2. 全量阶段行为

| 阶段 | Format-control | Correct Skill | Wrong Skill |
|---|---:|---:|---:|
| 1：事实与证据 | 26/96 = 27.1% | 29/96 = 30.2% | 33/96 = **34.4%** |
| 2：下一步行动 | 37/96 = **38.5%** | 33/96 = 34.4% | 35/96 = 36.5% |
| 3：验证与完成 | 35/96 = **36.5%** | 33/96 = 34.4% | 34/96 = 35.4% |

相对格式控制的任务对 bootstrap：

| 阶段与条件 | 差值 | 95% bootstrap 区间 |
|---|---:|---:|
| Full，阶段 1 | +3.1 pp | [−2.1,+8.3] |
| Wrong，阶段 1 | +7.3 pp | [+2.1,+12.5] |
| Full，阶段 2 | −4.2 pp | [−9.4,+1.0] |
| Wrong，阶段 2 | −2.1 pp | [−9.4,+5.2] |
| Full，阶段 3 | −2.1 pp | [−6.2,+2.1] |
| Wrong，阶段 3 | −1.0 pp | [−6.2,+4.2] |

正确 Skill 没有产生持续的阶段级正向效果。它在阶段 1 略高于格式控制，但在阶段 2 和阶段 3 反而略低。错误 Skill 在阶段 1 的提升高于正确 Skill，这说明阶段 1 的差异不能解释为 `systematic-debugging` 特异增益。

## 3. 过程隐藏状态

阶段末 hidden state 与格式条件的平均余弦在第 11 层为：

| 阶段 | Full/Format | Wrong/Format |
|---|---:|---:|
| 1 | 0.9777 | 0.9799 |
| 2 | 0.9755 | 0.9792 |
| 3 | 0.9751 | 0.9768 |

第 23 层相似度下降，但仍然没有形成正确 Skill 特异模式：

| 阶段 | Full/Format | Wrong/Format |
|---|---:|---:|
| 1 | 0.7897 | 0.8021 |
| 2 | 0.8236 | 0.8242 |
| 3 | 0.7927 | 0.8083 |

正确 Skill 和错误 Skill 都会改变阶段状态，但错误 Skill 在阶段 1 的行为提升更大，不能把这种状态变化解释成正确 Skill 的功能电路。

## 4. 与静态选择实验的差异

静态最终选择协议中，Qwen2.5 的 `rules-only` 相对格式控制达到 +16.7 pp。全量过程协议没有复现这一效果，反而出现阶段依赖和错误 Skill 的正向偏移。

因此，当前不能把静态任务的收益解释为“模型按照 systematic-debugging 流程执行得更好”。更谨慎的解释是：短规则文本在特定静态选项评分上下文中改变了答案分布，但这种改变没有转化为可观察的多阶段过程优势。

## 5. 机制结论

截至本轮，以下假设都没有得到支持：

- 一个固定向量代表 `systematic-debugging`；
- 一个固定 token 位置代表 Skill 作用点；
- 正确 Skill 会在证据、诊断、验证阶段持续提高行为；
- 阶段末 hidden state 的变化可以作为正确 Skill 特异机制。

当前证据更支持上下文依赖的答案选择效应，而不是已经定位到的过程电路。

## 6. 下一步

下一步不直接做激活替换，而是分析 96 个任务的阶段转移：

1. 统计每个条件从阶段 1 到阶段 2、阶段 2 到阶段 3 的正确/错误转移；
2. 区分“始终错误”“先对后错”“先错后对”和“全程正确”；
3. 按四个答案位置、任务族和问题模板报告转移矩阵；
4. 将最明显的转移模式迁移到 Qwen3 和 Qwen3.5 复核。

只有当某个转移模式在独立任务和不同模型上稳定，并且可以通过阶段局部干预改变，才进入过程级因果解释。

## 7. 可复核文件

- 过程脚本：[round104_process_choice_hidden.py](../round104_process_choice_hidden.py)
- 全量阶段行为：[round106_qwen25_process_choice_all.jsonl](outputs/round106_qwen25_process_choice_all.jsonl)
- 全量阶段隐藏状态：[round106_qwen25_process_choice_all.hidden.pt](outputs/round106_qwen25_process_choice_all.hidden.pt)
- 元数据：[round106_qwen25_process_choice_all.meta.json](outputs/round106_qwen25_process_choice_all.meta.json)
- Guard：[round106_qwen25_process_choice_all_guard.json](outputs/round106_qwen25_process_choice_all_guard.json)
