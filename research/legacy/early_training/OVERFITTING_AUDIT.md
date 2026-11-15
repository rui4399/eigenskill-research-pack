# 当前实验过拟合审计

日期：2026-06-03

## 结论

当前 v2 训练结果存在严重 train/eval 泄漏，不能作为论文级泛化证据。它只能说明：在一个模板化、低熵、同分布甚至重复数据的环境里，小模型可以学会输出格式；不能说明 EigenSkill 方法具备真实泛化能力，更不能支撑中科院一区/二区期刊的主实验。

## 审计结果

数据路径：

```text
C:\Users\18042\Documents\Codex\2026-06-01\chatgpt-context-request-algorithm-system-co\data_eval\eigenskill_v2
```

硬指标：

| 指标 | 数值 |
| --- | ---: |
| train 样本数 | 7200 |
| eval 样本数 | 1440 |
| train/eval 完全重复样本 | 1339 |
| train/eval input 重复样本 | 1339 |
| prompt template 数量 | 13 |

分 skill 审计：

| skill | train | eval | eval unique input | train/eval input overlap | eval unique output | output entropy bits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| command_normalization | 900 | 180 | 111 | 106 | 10 | 3.317 |
| field_extraction | 900 | 180 | 88 | 88 | 8 | 2.950 |
| intent_routing | 900 | 180 | 44 | 43 | 2 | 0.997 |
| json_repair | 900 | 180 | 20 | 20 | 4 | 1.986 |
| packet_encode | 900 | 180 | 16 | 16 | 16 | 3.941 |
| safety_gate | 900 | 180 | 6 | 6 | 3 | 1.564 |
| sensor_event_triage | 900 | 180 | 6 | 6 | 4 | 1.890 |
| unit_time_normalize | 900 | 180 | 138 | 50 | 12 | 3.447 |

## 风险解释

1. **重复泄漏**：1339/1440 eval 样本在 train 中完全出现过，`96.60%` 纯模型 exact 主要是记忆能力和格式拟合，不是泛化。
2. **模板过窄**：只有 13 种 prompt template。模型容易学到固定模板到固定输出的映射。
3. **输出低熵**：多个 skill 的输出类别很少，例如 `intent_routing` 只有 2 类，`safety_gate` 只有 3 类。
4. **hybrid 指标膨胀**：`unit_time_normalize` 被 deterministic parser 完全覆盖，`99.93%` hybrid exact 应作为工程旁路演示，不应作为模型量化或 Eigen-routing 的算法指标。
5. **任务与量化主题弱耦合**：JSON 修复、家居命令、字段抽取等任务无法自然支撑“数学量化方法”的理论贡献。

## 该如何在论文中处理

可以保留为 appendix 或工程动机：

> A toy skill-routing prototype exposed that low-entropy skills are better handled by deterministic or specialized kernels than by forcing a small LLM to memorize them.

但主文不能把它写成：

- 已证明 EigenSkill 泛化；
- 已证明 O(d) 旁路成立；
- 已证明量化方法有效；
- 已达到期刊级 benchmark。

## 下一步必须补的审计

- disjoint template split：train 和 eval 模板完全不同；
- lexical split：输入实体、数值、单位、设备名完全不重叠；
- OOD split：中文/英文、口语/书面语、长短输入、噪声输入；
- public benchmark：至少引入 GSM8K/MMLU/C4/Wikitext/LongBench/Needle 等一部分；
- ablation：无 LoRA、普通 LoRA、hybrid、quantized hybrid、rotation/hessian-aware quantization 对比；
- calibration leakage 检查：校准集、训练集、测试集严格隔离。
