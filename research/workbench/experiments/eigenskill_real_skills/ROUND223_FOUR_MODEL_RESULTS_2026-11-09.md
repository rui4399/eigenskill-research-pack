# R223：四模型完整输入开发实验结果与交互候选复核

日期：2026-11-09。本轮执行四模型统计，未重新生成这些模型的答案。四个真实预训练模型各220条已通过审计，共880条条件记录；实际只有22个共享公开开发任务。OLMo仍在原串行队列运行，不纳入本报告。

## 协议与来源

BF16、无量化，官方聊天模板，冻结生成及评分协议。统计脚本核验原始SHA、审计通过、任务条件完整覆盖及跨模型user消息一致。三种对照为None、Format和每个Skill自身结构对照。结构对照不匹配token长度；独立适用性审核未完成，不能将其他Skill自动称为Wrong。

统计采用seed=206的10000次配对任务Bootstrap，各模型和条件共同使用同一任务抽样索引。区间未进行多重比较校正，不是独立最终测试或确认性显著性。当前任务级重采样并不证明任务语义族独立。

## 全条件成功数（分母均22）

|条件|SmolLM2-1.7B-Instruct|Qwen2.5-1.5B-Instruct|Qwen3-0.6B|Qwen3.5-0.8B|
|---|---:|---:|---:|---:|
|none|0|1|1|2|
|format-control|0|2|1|4|
|systematic-debugging|0|2|0|2|
|verification-before-completion|0|2|1|3|
|property-based-testing|1|2|1|1|
|mcp-builder|1|3|1|2|
|structure-control:systematic-debugging|0|1|1|2|
|structure-control:verification-before-completion|0|2|1|2|
|structure-control:property-based-testing|0|2|1|2|
|structure-control:mcp-builder|0|1|1|2|

## 各对照逐题收益及交互

下列区间和交互值均以百分点表示。修复/损害为配对的不同语义任务数，非新增独立样本。

### 对照：none

|模型|Skill|修复/损害|绝对收益及95%区间(pp)|双中心化交互及95%区间(pp)|
|---|---|---:|---|---|
|SmolLM2-1.7B-Instruct|systematic-debugging|0/0|+0.00 [+0.00, +0.00]|-0.57 [-2.84, +1.70]|
|SmolLM2-1.7B-Instruct|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|-2.84 [-8.24, +1.14]|
|SmolLM2-1.7B-Instruct|property-based-testing|1/0|+4.55 [+0.00, +13.64]|+2.84 [-1.70, +7.95]|
|SmolLM2-1.7B-Instruct|mcp-builder|1/0|+4.55 [+0.00, +13.64]|+0.57 [-1.42, +2.84]|
|Qwen2.5-1.5B-Instruct|systematic-debugging|1/0|+4.55 [+0.00, +13.64]|+0.57 [-3.41, +5.40]|
|Qwen2.5-1.5B-Instruct|verification-before-completion|1/0|+4.55 [+0.00, +13.64]|-1.70 [-7.95, +4.55]|
|Qwen2.5-1.5B-Instruct|property-based-testing|2/1|+4.55 [-9.09, +18.18]|-0.57 [-9.38, +8.52]|
|Qwen2.5-1.5B-Instruct|mcp-builder|2/0|+9.09 [+0.00, +22.73]|+1.70 [-2.27, +6.53]|
|Qwen3-0.6B|systematic-debugging|0/1|-4.55 [-13.64, +0.00]|-1.70 [-4.55, +0.85]|
|Qwen3-0.6B|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|+0.57 [-5.68, +8.24]|
|Qwen3-0.6B|property-based-testing|1/1|+0.00 [-13.64, +13.64]|+1.70 [-6.53, +9.66]|
|Qwen3-0.6B|mcp-builder|0/0|+0.00 [+0.00, +0.00]|-0.57 [-3.41, +1.99]|
|Qwen3.5-0.8B|systematic-debugging|0/0|+0.00 [+0.00, +0.00]|+1.70 [-1.99, +6.25]|
|Qwen3.5-0.8B|verification-before-completion|1/0|+4.55 [+0.00, +13.64]|+3.98 [+0.57, +8.24]|
|Qwen3.5-0.8B|property-based-testing|0/1|-4.55 [-13.64, +0.00]|-3.98 [-10.51, +1.14]|
|Qwen3.5-0.8B|mcp-builder|0/0|+0.00 [+0.00, +0.00]|-1.70 [-6.25, +1.99]|

### 对照：format-control

|模型|Skill|修复/损害|绝对收益及95%区间(pp)|双中心化交互及95%区间(pp)|
|---|---|---:|---|---|
|SmolLM2-1.7B-Instruct|systematic-debugging|0/0|+0.00 [+0.00, +0.00]|-0.57 [-2.84, +1.70]|
|SmolLM2-1.7B-Instruct|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|-2.84 [-8.24, +1.14]|
|SmolLM2-1.7B-Instruct|property-based-testing|1/0|+4.55 [+0.00, +13.64]|+2.84 [-1.70, +7.95]|
|SmolLM2-1.7B-Instruct|mcp-builder|1/0|+4.55 [+0.00, +13.64]|+0.57 [-1.42, +2.84]|
|Qwen2.5-1.5B-Instruct|systematic-debugging|1/1|+0.00 [-13.64, +13.64]|+0.57 [-3.41, +5.40]|
|Qwen2.5-1.5B-Instruct|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|-1.70 [-7.95, +4.55]|
|Qwen2.5-1.5B-Instruct|property-based-testing|2/2|+0.00 [-18.18, +18.18]|-0.57 [-9.38, +8.52]|
|Qwen2.5-1.5B-Instruct|mcp-builder|2/1|+4.55 [-9.09, +18.18]|+1.70 [-2.27, +6.53]|
|Qwen3-0.6B|systematic-debugging|0/1|-4.55 [-13.64, +0.00]|-1.70 [-4.55, +0.85]|
|Qwen3-0.6B|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|+0.57 [-5.68, +8.24]|
|Qwen3-0.6B|property-based-testing|1/1|+0.00 [-13.64, +13.64]|+1.70 [-6.53, +9.66]|
|Qwen3-0.6B|mcp-builder|0/0|+0.00 [+0.00, +0.00]|-0.57 [-3.41, +1.99]|
|Qwen3.5-0.8B|systematic-debugging|0/2|-9.09 [-22.73, +0.00]|+1.70 [-1.99, +6.25]|
|Qwen3.5-0.8B|verification-before-completion|1/2|-4.55 [-18.18, +9.09]|+3.98 [+0.57, +8.24]|
|Qwen3.5-0.8B|property-based-testing|0/3|-13.64 [-27.27, +0.00]|-3.98 [-10.51, +1.14]|
|Qwen3.5-0.8B|mcp-builder|0/2|-9.09 [-22.73, +0.00]|-1.70 [-6.25, +1.99]|

### 对照：own-structure

|模型|Skill|修复/损害|绝对收益及95%区间(pp)|双中心化交互及95%区间(pp)|
|---|---|---:|---|---|
|SmolLM2-1.7B-Instruct|systematic-debugging|0/0|+0.00 [+0.00, +0.00]|-1.14 [-3.69, +1.42]|
|SmolLM2-1.7B-Instruct|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|-2.27 [-8.24, +2.84]|
|SmolLM2-1.7B-Instruct|property-based-testing|1/0|+4.55 [+0.00, +13.64]|+3.41 [-1.42, +8.52]|
|SmolLM2-1.7B-Instruct|mcp-builder|1/0|+4.55 [+0.00, +13.64]|+0.00 [-2.56, +2.56]|
|Qwen2.5-1.5B-Instruct|systematic-debugging|1/0|+4.55 [+0.00, +13.64]|+2.27 [-2.84, +8.81]|
|Qwen2.5-1.5B-Instruct|verification-before-completion|1/1|+0.00 [-13.64, +13.64]|-3.41 [-14.20, +5.40]|
|Qwen2.5-1.5B-Instruct|property-based-testing|2/2|+0.00 [-18.18, +18.18]|-2.27 [-12.22, +7.39]|
|Qwen2.5-1.5B-Instruct|mcp-builder|2/0|+9.09 [+0.00, +22.73]|+3.41 [-1.70, +9.94]|
|Qwen3-0.6B|systematic-debugging|0/1|-4.55 [-13.64, +0.00]|-2.27 [-5.40, +0.57]|
|Qwen3-0.6B|verification-before-completion|0/0|+0.00 [+0.00, +0.00]|+1.14 [-5.68, +9.09]|
|Qwen3-0.6B|property-based-testing|1/1|+0.00 [-13.64, +13.64]|+2.27 [-6.25, +10.23]|
|Qwen3-0.6B|mcp-builder|0/0|+0.00 [+0.00, +0.00]|-1.14 [-4.26, +1.70]|
|Qwen3.5-0.8B|systematic-debugging|0/0|+0.00 [+0.00, +0.00]|+1.14 [-2.84, +5.97]|
|Qwen3.5-0.8B|verification-before-completion|1/0|+4.55 [+0.00, +13.64]|+4.55 [+0.57, +9.66]|
|Qwen3.5-0.8B|property-based-testing|0/1|-4.55 [-13.64, +0.00]|-3.41 [-9.94, +1.99]|
|Qwen3.5-0.8B|mcp-builder|0/0|+0.00 [+0.00, +0.00]|-2.27 [-6.82, +1.70]|

## 如何解释新的候选

每种对照的16个交互单元中，只有Qwen3.5 × verification-before-completion的未校正区间排除零；三种对照重复使用同一批记录，不能视为三次独立复现。相对None和Format的交互均约+3.98pp，相对自身结构对照约+4.55pp。

该Skill在Qwen3.5上成功3/22，None为2/22，Format为4/22，自身结构对照为2/22。因此相对None为+4.55pp，相对Format为−4.55pp，相对结构为+4.55pp。相对Format的交互仍为正，反映去除主效应后的相对关系，不代表绝对能力改善。不得将其写成稳定赋能或因果机制发现。

其余交互区间包含零也不证明不存在效应。成功率低、22题小样本、探索性多比较、适用性未审及结构长度不匹配均限制推断。四模型仅覆盖Qwen与Smol两个开发团队来源，不代表四个独立模型家族。4×4中心化矩阵的秩上限为3，是尺寸约束，不是潜在能力维度发现。

## 数据建设与下一步

当前62个作者开发任务已集成并通过3100项CPU输入预检；映射50个候选场景族，尚不是独立性认证。248组Skill–任务关系待独立审核，完成0。校准0/64、最终0/256。原运行队列仍为22题，未被扩展清单替换。

继续原OLMo批次并完成第五模型审计；其后按冻结协议汇总五模型。对Qwen3.5候选优先做逐题转换及删题敏感性核验。完成适用性和场景族独立审核后，才冻结真正独立的校准/最终集。保持暂停量化、训练、权重编辑和激活干预；不复活R158已撤回的长Skill损害解释。

## 可复核文件

- 统计：outputs/round206_SmolLM2-1.7B-Instruct__Qwen2.5-1.5B-Instruct__Qwen3-0.6B__Qwen3.5-0.8B_cross_model_controls.json
- 分析脚本：sources/round206_cross_model_controls.py
- 审计及原始答案：outputs/round191_<model>_audit.json / control_behavior.jsonl

### 原始文件SHA256

- SmolLM2-1.7B-Instruct: `a8baa8297c2af3b6ebea6cb4fcb2cbe2ede25ca244b9dcbe4b92a1fe55444d3e`
- Qwen2.5-1.5B-Instruct: `9374e15ab8fae907a4a62924c087465d4ecaf6b0ab01bb02de22ff6ed3436c80`
- Qwen3-0.6B: `4b4cc8c6c0ef5e3214514f30583c779013896e2399cf7ef5d89e3a01a0afb615`
- Qwen3.5-0.8B: `bdd8f591b3b852becaf267ecdc3742a814aa82a382b52756bd6079e73c215500`
