"""Build one complete, auditable EigenSkill dossier from local reports and artifacts."""
from __future__ import annotations
from pathlib import Path
import re, hashlib, json, zipfile
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'EIGENSKILL_COMPLETE_EXPERIMENT_DOSSIER_2026-11-08.md'
PACK=ROOT/'EIGENSKILL_COMPLETE_EXPERIMENT_DOSSIER_2026-11-08.zip'
REPORTS=sorted(p for p in ROOT.glob('*.md') if p!=DEST)
OUTPUTS=sorted(p for p in (ROOT/'outputs').rglob('*') if p.is_file())
SOURCES=sorted(
    [p for p in ROOT.glob('*.py') if p.is_file()]
    +[p for p in (ROOT/'sources').rglob('*') if p.is_file() and p.suffix in {'.py','.md'}]
    +[p for p in (ROOT/'skill_variants').rglob('*') if p.is_file()]
)

lead=r'''# EigenSkill 本地实验全量汇报与原始报告合订本

> **2026-11-08 R159 协议恢复结果**：三模型在旧24道语义原题×四位置的BF16重跑中，修复后的 Full（实际为 SKILL.md 前450 token）正确率为 Qwen3 88.5%、Qwen2.5 77.1%、Qwen3.5 95.8%；对应 Format 为79.2%、87.5%、94.8%。旧约30%的长条件结果不可使用。R82/R85 的短条件输入完整；R155/R157 未发现同类截断。详见 `ROUND159_FIXED_INPUT_BEHAVIOR_2026-11-08.md`。本段优先于下方旧综合分析。

> **2026-11-08 重大更正（R158）**：R63/R64 长文档条件的提示全部被截断；四选项通常不完整，末尾答案指令全部丢失，候选答案只评分首个 token。R60–R62 使用同类代码。原合订本中“长 Skill 文档显著降低表现”“长上下文注意力竞争”的解读撤回，相关准确率不能与短条件直接比较。请先读 `ROUND158_LONG_CONTEXT_TRUNCATION_AUDIT_2026-11-08.md`。R82/R85 的短规则信号需单独复核对应任务长度。

**编制日期：2026-11-08。** 本文件把本地 `experiments/eigenskill_real_skills` 目录内的报告、可见的源代码、输出和最近两轮的审计结论合并到一个可检索文档。正文是重新撰写的综合分析；文末附全部原报告全文，保留其原始表述供核对。原报告中的数字不因收入附录而自动获得复核认证。这里的“全部”指当前本地实验目录可见材料，不推断缺失的聊天附件或别处未入库的运行。

> **阅读规则。** 优先读本文件第一至十一章，再按第十二章索引跳到各原报告。旧报告发生协议更正时，以后来的审计为准。相同题干的选项排列、同一场景模板的三条实例、同一结果上的多次重算，都不得当成新增独立任务或独立模型实验。

## 一、最重要的阶段判断

1. **文本行为效应存在，但高度依赖模型、任务和测量协议。** Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B 的受控四选一任务中，正确 Skill、错误 Skill、规则摘要、格式控制和长文本控制均可能改变正确率。效果方向随任务池改变；不能报告一个脱离任务分布的“Skill 增益”。
2. **内部状态变化可测量，不等于专属功能机制。** 多阶段 hidden-state 差异及跨层余弦有可重复模式；正确与错误 Skill 的变化方向往往相近。留出任务预测、激活替换和独立任务复现没有形成稳定的 Skill 特异机制证据。
3. **直接权重编辑暂不成立。** 约4%相对 Frobenius 扰动的等幅比较中，目标方向放大没有提升目标 Skill 条件准确率；移除可降低它，但 placebo 和 random 控制不足以支持专属方向。权重扰动范数也不等于真实输入上的模块输出扰动范数。
4. **在特定 Qwen3.5 任务池上，真实 Skill 文本诱导的平均激活方向可能优于均匀随机方向。** 修正选项物理行序并严格等幅后，8道语义原题 × 四种行序，Full +9.4 pp，Wrong +12.5 pp，100条随机方向平均 −1.0 pp。随机中0/100达到 Full 的增益；这是固定旧题库上的探索性比较。Wrong 更强，Full−Wrong 为0，因而不能把它称为 `systematic-debugging` 专属能力。
5. **直接的跨 Skill 选择性试验目前为负/不确定。** 按场景簇划分的两方向交叉实验得到交互 +1.7 pp，簇 Bootstrap 95% 区间 [−4.6,+7.9] pp；Debugging 任务中两方向平均正确率相同。测试仅4个和5个场景簇，未达到每类32道独立新题。
6. **本项目下一道门槛是新任务上的选择性，而不是增加层数或重复改权重。** 当前的正信号最合理地定位为“真实参考文本相关的状态调控候选”，其具体成分、任务外泛化和规则选择性未证实。

## 二、材料范围、模型和证据级别

本地主要三模型为 Qwen3-0.6B、Qwen2.5-1.5B-Instruct、Qwen3.5-0.8B。早期总结还记录 Qwen3-1.7B、SmolLM2 合并研究产物及360M LoRA 探索；它们的来源与三模型后期 BF16 对照不同，不能混为一个预训练基线。早期总结明确区分 Qwen2.5/Qwen3 官方本地 checkpoint、SmolLM2 FP16 合并产物及小样本 LoRA 信号。后期主要实验均采用本地非量化 BF16 推理。Skill 来源包括 Superpowers 的 `systematic-debugging`、本地 `verification-before-completion`、`brainstorming`，以及 `project-tracker`、`caveman`、`shadcn` 和其他样式/过程 Skills。实验中的手工研究探针是真实模型输入，不是外部真实 Agent 工具执行成功率。

按证据类型阅读：**运行**指实际模型前向或干预；**重算**指对既有输出统计分析；**协议审计**指纠正样本单位、标签、源目标关系；**未见任务**通常只表示与某轮训练/探针集合不相同，未必是与整个研究历史独立；**正结果**只在所列模型、任务、评分协议和条件下成立。本文不会把早期合成实验或代理题解释成真实预训练模型机制。

### 关键比较量

设 `F` 为格式控制，`C` 为正确 Skill，`W` 为错误 Skill。`G=Acc(C)-Acc(F)` 衡量相对格式基线的变化；`R=Acc(C)-Acc(W)` 衡量正确与错误文本的差异。两者不同：错误文本自身可能扰乱模型。模型×Skill 加性交互残差应去掉模型和 Skill 的主效应；但仅3模型时，中心化交互矩阵秩至多2，不能据低秩声称发现2维神经能力。激活试验中的 `Full−Wrong` 是两个状态差分的向量差；正确率差 `Acc(Full)-Acc(Wrong)` 是另一对象。它们在报告里应分别标明。

## 三、基础行为、权重编辑与过程表征：早期至 R16

早期实验先比较无 Skill、正确 Skill、错误 Skill、格式/控制文本。它确认真实文档会改变输出和隐藏状态，但长上下文、结构化回答、选项偏置尚未充分隔离。`RESULTS_SUMMARY` 记录三模型 BF16 主线，以及小模型权重编辑和更小模型适配探索。Qwen3-0.6B 的等 Frobenius 编辑把方向改变量统一到约4%。在36道 validation 题上，原模型无 Skill 80.6%、正确 Skill 58.3%；Primary remove 77.8%/52.8%；Placebo remove 80.6%/58.3%；Random remove 77.8%/58.3%；Primary add 88.9%/58.3%。一题约2.78 pp。Primary add 只改善无 Skill；该方向不能被解释为可增强正确 Skill 能力的权重方向。与此有关的模块输出扰动并未做严格等幅匹配。

R12 在 Qwen3-0.6B BF16 上用 `systematic-debugging`、`verification-before-completion` 分三阶段提取内部状态。正确与错误 Skill 相对 None 的变化方向余弦依次为0.963、0.939、0.937，提示强共同成分，也可能是格式、长度或分阶段要求。R13 以 Format-control 为基线拆共享与特异，格式相关方向的三阶段平均余弦约0.964、0.962、0.952；特异残差在前后半任务的稳定性较弱。R14 增加 `brainstorming`，跨 Skill 相近方向延续，但新增 Skill 的特异方向前后半余弦并不稳定。R15 的24条条件记录显示 Correct 与 Format 都为41.7%、Wrong 25.0%；每个 Skill 只有8题，不能支持泛化。R16/多模型矩阵转向模型×Skill×任务相互作用，并提出相关、无关、冲突三种任务关系。

## 四、`project-tracker` 行为、规则和隐藏特征链：R17–R35

R17 完整 Skill、规则版、仅格式版、Wrong 同测。规则版相对格式版在三模型都出现正向点估计（Qwen3 +25.0、Qwen2.5 +16.7、Qwen3.5 +25.0 pp），但仅少量场景簇，簇区间均含0。R18 换第二套模板，三模型规则版相对仅格式为+8.3、+25.0、+8.3 pp；任务模板改变了效应。R19 移除单条规则后，所谓“不臆造未知信息”在一套题中看似关键；R20 等长度对照发现该结论在V17/V18之间反向或不稳定，不可把单条规则锁定为普适机制。R21 把不确定性与操作类任务分开，显示规则×任务类别交互候选。

R22–R24 检查 hidden-state 对逐题收益的预测。`non-unknown-only` 的留一题族 AUC 在两套探针中约0.778/0.813，置换高于观测的比例约0.013/0.017；`unknown-only` 不复现。位置控制显示 question 末尾 AUC 可达约0.800，但它仍是分类预测而不是因果机制，且后续更严格任务对留出没有稳定延续。R25–R27 在Qwen3-0.6B第14/21层做同题激活替换：不确定性类出现2/24个净修复，操作类无变化；反向替换并未产生相反退化。R28独立题族上变成零净变化。R29扩大池后仅一题族翻转；R30簇Bootstrap 的源特异 margin 对比区间跨0。R31三模型比较中 Qwen3/Qwen2.5 仅小幅个别题族变化，Qwen3.5 两层无同样正效应；R32相对深度扫描也没有稳定共同层位。

另一条行为链 R16–R35 关注 `caveman`、`project-tracker`、`shadcn`。V3 的 `project-tracker` 在三模型相对 Format +8.3/+16.7/+25.0 pp，但每 Skill 12–18题，Wrong 对照比 Format 普遍少一题，不能将 Correct−Wrong 全归因于赋能。R33 双中心化交互对多数单元并不稳。R34 先发现未平衡题库污染，改用48任务平衡版；R35扩展八任务族，`project-tracker` 的方向虽常偏正，幅度和置信区间随模型、题族变化。结论是候选模型×Skill×任务效应，不是已定位的专属电路。

## 五、任务关系、格式与长度控制：R36–R41

R36 将任务按 applicable、inapplicable、dual、conflict 外部化为120条研究探针。三模型总体 Correct−Format 分别 +15.0、+4.2、+13.3 pp，但 Correct−Wrong 分别仅 +2.5、−5.8、−0.8 pp。较大的文本收益大多不能区分正确与错误 Skill。R37 针对 `systematic-debugging` 加入规则摘要、格式匹配、改写、placebo；Qwen3 完整 Skill 90.9%，格式33.3%，但 Wrong 66.7%、Placebo 75.8%，且规则摘要未重现完整效果。R38 发现致命的位置偏差：原始与反向选项排列的正确率差可达33–64 pp。

R39用四种选项位置更正，Qwen3 的 Full−Format 缩为+7.6 pp，Qwen2.5 为−6.8 pp，Qwen3.5 为−8.3 pp。R40在120题对×四排列×八条件上进一步测得 Full−Format 总体约+3.5、−7.7、−3.3 pp；按关系分层表现不同，不能沿用R37单一大幅正收益。R41使用48个原始题对（Relevant、Irrelevant、Conflicting各16，四位置版本共192条）留出，Qwen3总计+2.1、Qwen2.5−7.8、Qwen3.5−15.1 pp。这里的“独立”是相对R40题库；报告仍需检查情境模板/历史探索的重用边界。这一链表明任务设计和选项位置可反转表面结论。

## 六、多层/多 token/过程干预：R42–R59

R42在16个原始Relevant任务的64个位置版本上，最好的隐藏标量层 AUC 0.706，但行为 margin 基线0.806，hidden 没有超越简单输出信号。R43–R44第11、6/17/23层单点激活替换，64条位置版本的准确率均无变化。R45自由生成过程的答案解析覆盖只有 Format 50%、Full 75%、Wrong 81.3%；解析子集全对不能作为总体能力证据。R46八 token 连续替换在旧题上得到+6.3 pp，R47 Relevant/Irrelevant 都+6.3 pp，选择性不足；R48未见题三关系均0净变化。R49 soft margin 说明 logits 仍有变化，Relevant 的 Full 平均 margin 甚至−0.0201，不能将准确率未变解释为内部完全无作用。

R50–R53把干预放到阶段2。Qwen3.5 的32位置版本基线/Full同为81.2%；Qwen3为87.5%→93.8%（仅2道净修复）；Qwen2.5同为84.4%。R55在另一批独立Relevant任务上，Qwen3由95.3%降到93.8%，没有复现R52。R56以题对级 Bootstrap 看模型×任务关系交互，R57开发集的阶段2第23层分类达到75.0%、置换p≈0.0082；R58未见任务仅43.8%、p≈0.694，候选过程表征失效。R59三模型未见任务上 Full/Wrong 相对Format大幅下降，凸显文档长度/截断/提示结构可能统治测量；后续长度对照必须先行。

## 七、短规则、长文档控制与预测复验：R60–R102

R60：Qwen3.5在一组任务上 Format 95%、短规则94%、长度控制33%、完整Skill30%、Wrong31%。R63三模型汇总：短规则相对Format在Qwen3/Qwen2.5约+6 pp，在Qwen3.5约−1 pp；长文档/等长控制多下降约40–65 pp。R64进一步做结构匹配中性控制，其正确率与长度控制同样很低，说明不能把 Full 下降简单归因于规则语义；长文本、结构、干扰和截断要分开。R65/R68三模型hidden states中规则与Format的余弦普遍很高，结构控制同样产生状态差异；高余弦本身不预测行为。R70相关性扫描的若干相关系数随关系类别换符号。

R73换较难Relevant题，Qwen3.5短规则相对Format由0附近转为−2.1 pp。R76三模型较难题中 Qwen2.5短规则+8.3 pp，其余两模型−4.2/−2.1。R79核对三模型 hidden 差异没有简单统一关系。R80任务对级留一及最大层置换校正后，三模型最大绝对相关0.427/0.327/0.748对应p≈0.827/0.649/0.130，均不足以确认隐藏状态预测机制。

R82 Qwen2.5 在新Relevant题上短规则84.4%对Format67.7%（+16.7 pp，配对区间[+3.1,+31.2]），R85三模型同题复核 Qwen3仅+1.0、Qwen3.5 +3.1 pp，形成模型依赖的行为候选。R89隐藏余弦仍无法解释谁受益；R93任务对级隐藏预测最大跨层相关0.183/0.332/0.565，对应置换p≈0.966/0.814/0.409，不支持可靠外推。R95 Qwen2.5短规则源激活替换仅+3.1 pp，随机+2.1 pp；R97 token位置定位的最大层p均高于0.66；R99/R102逐条删除规则，单句删除影响多在±1–2 pp，尚未找到独立必要规则。R105/Qwen2.5生成式多阶段协议因答案格式解析失败而被舍弃；R107三阶段全量选择题中Correct无稳定优于Format，Wrong在阶段1反而更高；R108转移分析没有 Skill 专属过程链证据。R116–R119发现Qwen3.5预测字母强烈偏第一标签，循环标签与批量化校验是在修测量工具，不是能力突破。

## 八、Qwen3.5第23层激活链与后续审计：R121–R157

R121/R124在旧的96条位置版本（24道语义原题×4）上，Qwen3.5的Format/Full/Wrong约78.1/93.8/96.9%，Qwen3为96.9/92.7/87.5%，Qwen2.5为96.9/96.9/88.5%。模型依赖和Wrong更强是主现象，不能把Full优势说成正确Skill机制。R127/R132隐藏范数与逐题行为相关在Qwen3.5第23层可达Wrong约+0.427，Qwen3约−0.160、Qwen2.5约−0.102；且早期逐位置p值不能替代按语义原题聚类。R133等留一检验应优先按原题分组。

R135同题第23层替换小样本 Qwen3.5 Full 22/24、Wrong23/24、Baseline21/24。R141扩大到96条位置版本后 Qwen3.5 Baseline76、Full90、Wrong93、Random73；Qwen3 Baseline92、Full90、Wrong88、Random93；Qwen2.5 Baseline93、Full94、Wrong86、Random93。Qwen2.5旧报告一处文字把+1.0/−7.3写成两个负值，后已修正。96条是24原题×4位置版本，不能视为96独立样本。

R144所谓24次跨任务替换得到Full/Wrong均2/24，但协议审计指出其中18/24源目标实际来自同一语义题的不同选项位置；故不能宣称“跨不同任务完整状态移植失败”。R147平均差分旧表：Baseline35/48、Full43/48、Wrong44/48、Specific37/48、Random39/48。R151审计指出48条目标仅12道语义原题×4位置版本；合并所有排列按答案语义评分后五条件全是12/12。旧表仍可解释“不同位置的平均正确率”变化，不能解释原题级能力提升。R149的100随机试验只在shift-0上运行，天花板12/12；R150混合版本未落盘，二者不能作严格零分布依据。R152真实Qwen3.5 BF16回写核验中block22 hook输出与hidden_states[23]最大差0，原样回写末端logits最大差0；仅验证一个短提示。

R155重新真实轮换物理选项行、按同一 `epsilon·||h||` 注入100个固定随机方向：8原题×4行序，Baseline13/32、Full16/32、Wrong17/32、Specific13/32，Random均值约12.7/32。校准集锁定epsilon=0.1，原始方向范数Full2.759、Wrong1.804、Specific2.137。100随机中0条达到Full增益，经验单侧修正p=(0+1)/(100+1)=0.0099仅为这组旧题及已选协议的条件性探索数，非全新任务确证显著性。按语义原题簇配对，Full−Wrong −3.1 pp，95% CI[−12.5,+6.2]；Full−随机均值+10.3 pp，CI[+1.5,+20.2]。模型状态可能含有随机方向没有的作用，但专属Skill成分未找到。

R157直接比较两份真实Skill方向与两类任务。按场景簇区分源、校准、测试，epsilon=0.03。Debugging测试4簇12实例、Verification测试5簇15实例，各实例四行序。Debugging：Baseline35.4%、A37.5%、B37.5%、Common37.5%、随机均值37.1%；Verification：Baseline53.3%、A51.7%、B53.3%、Common51.7%、随机52.3%。交互I=+1.7 pp，9簇Bootstrap区间[−4.6,+7.9]。A任务没有A相对B的优势；B任务仅小幅B相对A优势。该旧题库多次被用于研究，样本也不满足32+32独立新题要求，不能用正号报告Skill特异性。

## 九、哪些发现可保留，哪些已经撤回

| 命题 | 当前证据 | 处理 |
|---|---|---|
| 真实Skill文本可改变真实模型在研究探针上的行为 | 多模型多条件观察到，方向随模型/题池改变 | 保留限定表述 |
| 不同模型对同一短规则的行为响应不同 | Qwen2.5较难/新Relevant任务呈正向，另两模型弱或负 | 保留为任务分布限定的交互候选 |
| hidden-state余弦/范数是Skill功能读数 | 留出、置换及简单基线对照不稳定 | 不成立 |
| 单一固定向量足以表示Skill | 权重编辑、特异方向与跨模型复验不支持 | 暂停 |
| `project-tracker` 对所有模型稳定赋能 | 不同模板、任务族下效果漂移 | 撤回宽泛版 |
| R37 Full 的巨大增益体现调试规则 | R38/39选项位置、R37 Wrong/Placebo对照 | 撤回 |
| R144 是纯跨原题移植失败 | 18/24同一语义题不同位置 | 撤回 |
| R147有48道独立目标任务 | 实为12原题×4位置 | 撤回；改报位置鲁棒性 |
| R155真实文档方向优于100个等幅随机方向 | 8旧原题，0/100随机达到Full | 探索性保留，不推广 |
| 正确Skill方向优于错误Skill方向 | R155 Wrong更强，R157交叉区间含0 | 当前不支持 |
| 可可靠地直接写权重增强Skill | 等幅编辑未有目标增益 | 当前不支持 |

## 十、统计和工程审计要点

**独立单位。** 对四排列题，原题/任务对才是主要采样单位；对同模板三实例，场景簇是更保守的单位。题目位置版本可以报告平均鲁棒性，但不能当作独立样本扩大CI精度。许多早期报告按记录数称“96题”“48任务”，只表示位置版本或条件记录；应先看生成脚本与 `pair_id`/`group`。

**后验选择。** 模型、层、Skill、任务池、epsilon、评分协议多轮反复试验。局部p值和CI不自动覆盖整个探索过程的多重比较；R155的0/100随机尾部也只对固定向量抽样族成立。若要确认，须在冻结协议后收集新场景簇，保留未看标签的测试集。

**严格等幅。** 相同权重Frobenius范数不等于相同模块输出改变；相同注入向量L2范数不等于相同最终logit扰动。R155/R157匹配 `epsilon·||h||`，但尚未成体系地报告下游模块输出范数、logit KL/ margin 及跨Skill退化。R147 Random匹配的是Specific而非Full的方向范数，不能用其单次随机试验推断Full高于随机零分布。

**真实模型来源。** 主要结论是本地预训练Transformer前向结果；LoRA/SmolLM2条目另有来源边界；手工设计的四选一探针不是真实仓库修改/工具调用的完成率；报告里的模型参数量与峰值显存依各原报告和guard，应在复现时重新读取 checkpoint 配置与硬件状态。

## 十一、下一步值得冻结的确认性协议

1. 两类Skill各至少32道**新的语义原题**，按场景簇预留，建议每类至少16–32个互不相近场景。问题文本、答案、标签和规则适用性在运行前审阅并封存。
2. 源、校准、测试按场景簇分割；新测试从未用于选模型/层/epsilon/Skill/措辞。固定Qwen3.5-0.8B BF16、第23层和目标状态末端位置，优先加入无选项位置问题的客观任务，再用四行序选择题诊断位置偏好。
3. 方向A、B、平均方向、格式/等长/结构控制与100固定随机方向同幅度；在独立校准集锁定epsilon。每条记录保留实际注入范数、下游模块输出差、logit/margin差和成功/失败标签。
4. 主指标预先定为 `I=[A(δ_A,T_A)-A(δ_B,T_A)]-[A(δ_A,T_B)-A(δ_B,T_B)]`；同时要求A/B在对应任务上的绝对收益、非对应任务保持率和相对于共享方向的优势。以场景簇为单位报告配对区间，说明多重比较。
5. 如果新题上仍无选择性，则把论文主线定位为“参考文本诱导的一般状态调控与失败边界”；保留Skill特异理论为未证实假说。只有选择性可复现后才研究更细层位、过程动作和权重编辑。

## 十二、全量材料索引说明

下面先列出本目录的每份报告，再附其全文。`ROUND`编号是文件命名序号，与聊天中“第N轮”有重号，不应视作单一严格时间轴；有些“报告”是协议、重算或总结而不是单独GPU运行。原报告全文中的历史解释可能与前文审计冲突，保留是为了复核发生了什么。最终还列出 `outputs` 每个文件的相对路径和大小、`sources`脚本清单；目录索引不是逐文件内容核验声明。
'''

def title(p:Path)->str:
    for line in p.read_text(encoding='utf-8',errors='replace').splitlines():
        if line.startswith('# '):return line[2:].strip()
    return '（未找到一级标题）'

parts=[lead,'\n### 原报告索引（全部收录）\n\n| 序号 | 文件 | 标题 | 字符数 |\n|---:|---|---|---:|\n']
for i,p in enumerate(REPORTS,1):
    content=p.read_text(encoding='utf-8',errors='replace')
    parts.append(f'| {i} | `{p.name}` | {title(p).replace("|","/")} | {len(content)} |\n')
parts.append('\n## 十三、原报告全文（按文件名排序，未改写原文）\n')
for i,p in enumerate(REPORTS,1):
    content=p.read_text(encoding='utf-8',errors='replace').rstrip()
    parts.append(f'\n\n---\n\n### 原报告 {i:02d}：`{p.name}`\n\n> 以下为本地文件原文；与前文审计冲突时以前文为准。\n\n{content}\n')
parts.append('\n\n## 十四、outputs 全文件清单\n\n仅索引路径与字节大小。`.pt`是二进制张量；guard文件表示运行监控，并不自动证明统计正确。\n\n| 序号 | 相对路径 | 字节 |\n|---:|---|---:|\n')
for i,p in enumerate(OUTPUTS,1):parts.append(f'| {i} | `{p.relative_to(ROOT).as_posix()}` | {p.stat().st_size} |\n')
parts.append('\n## 十五、根目录脚本、sources代码与Skill变体索引\n\n| 序号 | 相对路径 | 字节 |\n|---:|---|---:|\n')
for i,p in enumerate(SOURCES,1):parts.append(f'| {i} | `{p.relative_to(ROOT).as_posix()}` | {p.stat().st_size} |\n')
parts.append(f'\n---\n\n**材料清点：** 原报告 {len(REPORTS)} 份，outputs文件 {len(OUTPUTS)} 个，根目录/sources/skill_variants脚本或文本 {len(SOURCES)} 个。不同文件可能共享同一题库或同一运行输出；不能相加为独立实验次数。\n')
DEST.write_text(''.join(parts),encoding='utf-8')
checksum=hashlib.sha256(DEST.read_bytes()).hexdigest()
with zipfile.ZipFile(PACK,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(DEST,DEST.name)
    z.write(Path(__file__),f'sources/{Path(__file__).name}')
    for p in REPORTS:z.write(p,f'original_reports/{p.name}')
    for p in [ROOT/'outputs/round151_protocol_audit.json',ROOT/'outputs/round155_matched_null_analysis.json',ROOT/'outputs/round157_cross_skill_analysis.json']:
        z.write(p,p.relative_to(ROOT).as_posix())
with zipfile.ZipFile(PACK) as z: assert z.testzip() is None
print(json.dumps({'report_count':len(REPORTS),'output_files':len(OUTPUTS),'source_files':len(SOURCES),'dossier':str(DEST),'characters':len(DEST.read_text(encoding='utf-8')),'bytes':DEST.stat().st_size,'sha256':checksum,'zip_bytes':PACK.stat().st_size},ensure_ascii=False,indent=2))
