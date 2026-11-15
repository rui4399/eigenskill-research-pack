# R178：冻结调用协议的跨模型家族开发比较

## 本轮完成了什么

新增本地SmolLM2-1.7B-Instruct BF16真实生成8条，与R177的Qwen2.5-1.5B-Instruct比较。任务、协议及四个条件的参考文本逐字相同；分别使用各自官方聊天模板。没有量化、训练、修改权重或激活干预。本轮不是新任务复现，而是相同两个开发场景的第二模型比较。

## 结果

| 指标 | Qwen2.5-1.5B（R177） | SmolLM2-1.7B（本轮新增） |
|---|---:|---:|
| 真实生成 | 8 | 8 |
| 严格成功 | 0/8 | 0/8 |
| None / Structure / Property / Alternative成功 | 各0/2 | 各0/2 |
| 通过静态提交验收、进入执行 | 2/8 | 1/8 |
| 输出达到768-token预算 | 3/8 | 3/8 |
| 输入token范围 | 232–1643 | 252–1867 |
| 上下文容量预算 | 8192 | 8192 |

两模型共16次生成，仅涉及2个语义场景，不能把16条当16个独立任务。两个场景均为作者编写的development探针，独立审核0；任务—Skill关系尚未独立标注。Alternative为verification-before-completion，不应自动称为Wrong。

## SmolLM2逐条情况

| 场景 | 条件 | 达到输出上限 | 验收及执行 |
|---|---|---|---|
| 半开区间 | None | 否 | 源码后复述提示文本，解析拒绝；目视可见只给fn一个参数 |
| 半开区间 | Structure | 否 | 多段源码与解释，解析拒绝；生成未执行包装器 |
| 半开区间 | Property | 是 | 解释与重复断言，解析拒绝 |
| 半开区间 | Alternative | 否 | 可执行，六个实现各调用1次，但调用只传一个区间，参数错误；故障断言检出0/4，正确实现也不通过 |
| 游程编码 | None | 否 | 前后解释导致解析拒绝；局部测试包含正确示例，但未作为有效提交评分 |
| 游程编码 | Structure | 是 | 解析拒绝 |
| 游程编码 | Property | 否 | 解析拒绝 |
| 游程编码 | Alternative | 是 | 解析拒绝 |

不能从“局部示例正确”追认任务成功，不能根据结果事后放宽主评分。输出预算耗尽是独立限制，不能等同于无限预算下的能力失败。

## 审计与复核

运行前保存manifest，包含协议、任务、完整参考文档、runner和模板SHA256。审计重新检查runner哈希，并与R177清单逐项断言protocol/tasks/references相同；逐条重建官方模板、核对完整输入与token计数、检查输入加768不超过8192、解码输出token，并重放进入执行的提交。全部通过。

人工gold/空测试/无条件拒绝在两个场景的6项检查、36次实现执行符合预期。这是工程验证，不计模型成功数。运行继承R172/R176隔离与静态过滤边界，不是任意代码安全认证；没有测得本轮GPU显存峰值。Windows的nvidia-smi启动失败不影响已经完成的CUDA推理，但不应据此报告显存占用。

## 研究判断与下一步

本轮让“接口地板只发生在Qwen2.5”这一解释受到约束：另一训练体系在相同协议下也表现出明显验收与调用问题。但每家族一个模型、仅两个场景，不足以归因架构、家族或训练方法，更不能说明两个模型真实测试能力完全相同。

当前协议下没有可用于H1/H2效用估计的成功分布。继续在同两题上增加Skill或扫描提示，既不能证明适配性，也容易产生研究者选择偏差。

下一阶段采用两个明确分开的开发入口：其一是现有真实项目修复，验收修复后的外部测试；其二是测试内容生成，先用固定调用适配器把输入/预期实例送入被测函数，保留错误预期导致误杀正确实现的严格失败标准。后者是接口分解诊断，不能冒充自主测试编写或完整Skill执行。使用跨领域新开发场景，冻结接口后再作多模型、完整文档与结构对照比较。历史原始分数保持不变。

416场景、五/八模型正式矩阵、独立关系审核、H3预测与H4有效选择均未完成。本轮没有获得Skill特异效应或神经机制证据。

## 文件

- sources/round178_callable_tests.py：BF16生成器，拒绝覆盖已有结果。
- sources/round178_audit.py：完整输入与跨轮协议一致性审计。
- sources/round178_compare.py：仅描述性双模型汇总。
- outputs/round178_smol_callable_tests.manifest.json：运行前冻结清单。
- outputs/round178_smol_callable_tests.jsonl：8条完整原始输出。
- outputs/round178_grader_validation.json：人工评分器验证。
- outputs/round178_audit.json：审计结果。
- outputs/round178_cross_model_comparison.json：双模型逐条汇总。

在项目根目录复核：

```powershell
wsl.exe python3 experiments/eigenskill_real_skills/sources/round178_audit.py
wsl.exe python3 experiments/eigenskill_real_skills/sources/round178_compare.py
```
