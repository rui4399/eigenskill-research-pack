# EigenSkill：研究与实验档案

更新日期：2026-12-12。此仓库汇集模型–Skill–任务适配、功能表征、激活与权重干预、小模型工作流，以及量化（CSI / PTQ）与 Q4-only 评测研究。历史实验包含负结果和已被修正的解释。

**当前没有足够证据证明 ESA 带来了可迁移的 Skill 功能收益，也没有完成 R271 的正式 32 场景 × 5 条件确认实验；12 月仅 Q4 多轮工具矩阵整项通过为 0，长题 0%–10% 长度复核尚未跑完。** 工具链自检、规则包生成、评分重放一致均不等于算法有效。

## 2026-11 ~ 12 月进度与分支总览

| 分支 / 文档 | 内容范围 |
|---|---|
| `main`（当前分支） | R1–R271 档案、`research/index.html`、`docs/CONTEXT_ROUTING.md` 与下方 11–12 月进展摘要 |
| `codex/rtx3090-experiments-2026-06-16` | 2026-06 ~ 07-09 3090 量化冲刺（3B/7B/14B/Phi）与 AAAI CSI 稿件 |
| `codex/eigenskill-q-system-evidence` | 2026-06-16 75-gate 账本与 Qwen2.5-1.5B IFEval PTQ 基线 |
| **[项目总脉络与分支地图 (2026-12)](docs/PROJECT_ROADMAP_2026_12.md)** | 五阶段研究演进与公开/私有仓库职责划分 |
| **[CSI 四组实验与干预快检摘要 (2026-11-21)](docs/CSI_FULL_20261121_SUMMARY.md)** | `csi_full_20261121` 跨规模排序稳定性与 `n=8` 干预分配快检对照 |
| **[上下文比例与仅 Q4 研究摘要 (2026-12)](docs/Q4_ONLY_STUDY_202612_SUMMARY.md)** | 27B/35B 上下文曲线、9B Q4 选择题（9,216 条）、5 小模型试跑与 Q4 SkillsBench 四批次进度 |

## 阅读入口

- **[完整研究全貌 HTML](research/index.html)**：17 个章节、52 组研究记录，覆盖原始目标、猜想、结果、混淆因素与撤回理由。下载后直接在浏览器离线打开；正文、样式、搜索和目录都在单文件中，不依赖作者电脑、本地链接或外部资源。
- **[原始证据索引](research/evidence_index.json)**：最新五轮 R271 日志的实际聚合记录、完成状态和归档范围。
- **[上下文恢复的精简路由设计](docs/CONTEXT_ROUTING.md)**：说明如何只加载当前项目和少量关键线程，避免把全部历史当作默认背景。
- **[原始轨迹与结果](research/workbench/experiments/eigenskill_real_skills/outputs)**、**[执行代码](research/workbench/experiments/eigenskill_real_skills/sources)**：实际输入、输出、编辑、测试与评分记录，包括失败样本。

GitHub 的 HTML 文件页默认显示源码。阅读时使用文件页下载按钮下载 `index.html`，然后在浏览器打开。这个文件可以直接发给不在本机的合作者；访问此私有仓库本身仍需仓库权限。

## 研究目标与结论边界

原始目标是以可复用的人类程序性知识作为功能探针，研究 **Model × Skill × Task** 的适配关系，并探索预测、因果干预与可迁移的能力优化。长期方向包括 Skill-aware PTQ。R271 用于建立可信的工作流测量环境；预算规则选择只是整个研究的一部分。

| 研究线 | 已观察到的结果 | 当前解释 |
|---|---|---|
| 早期训练与 Hybrid | 原报告曾给出很高的任务准确率 | 1,440 条评估中 1,339 条与训练精确重复；模板和确定性解析旁路构成混淆，不能作为泛化证据 |
| 功能方向与因果干预 | 方向稳定、层位与激活干预存在局部现象 | 稳定不等于因果能力；等幅随机对照、位置变体和矩阵秩上界限制原解释 |
| R158 | 发现输入截断与答案评分问题 | 撤回此前由这些运行支持的长 Skill 崩溃解释，保留数据供追溯 |
| R233 | 五模型 × 22 题 × 10 条件，共 1,100 条输出 | 公开开发题上的功能测量；第三个 Qwen 模型为 Qwen3-0.6B |
| R251 | Qwen3.5-0.8B：Format 7/78、Debugging 9/78、MCP 9/78 | 冻结公开验收；增益伴随伤害，区间跨零。评分重放一致不证明测试覆盖完整 |
| R269 | Canonical 接口 23/24 可导入，13/24 功能通过 | 提交协议能改变可测量表现，仍是适应性开发校准 |
| R270 | 五组各 24 题，None/Format/Relevant/暂定 Wrong/Structure 分别通过 11/13/9/7/10 | 未观察到相关 Skill 比 Format 更好；任务与 Skill 适用性仍有限制 |
| R271 | 工具引擎和部分分阶段模型编辑已真实落盘；8 个作者工作流项目完成工程建设 | 不能再笼统称为模型完全无法编辑，也不能称为正式基准已完成 |
| ESA 规则选择 | 有结构化候选和预算规则包 | 16 条规则未经独立语义审核；72 包中任务/状态条件各有 6 个空包；未证明模型条件化或可迁移收益 |

### 最新五轮真实推理

下表来自日志的 `aggregate` 和 `completed` 记录，共 **72 次推理**。本次同步核对记录，没有重新运行 GPU 推理或历史评分。

| 运行 | 条件与最终通过数 | 日志 |
|---|---|---|
| 六题四组分阶段试点，24 次 | Free 1/6；Generic 2/6；Wrong 1/6；Relevant 2/6 | [完整轨迹](research/workbench/experiments/eigenskill_real_skills/outputs/r271_staged_four_arm_pilot.log) |
| 六题诊断消融，12 次 | Direct 2/6；Diagnose 2/6，通过同两题 | [完整轨迹](research/workbench/experiments/eigenskill_real_skills/outputs/r271_diagnosis_ablation.log) |
| 四题受控诊断，12 次 | Direct、普通诊断、Skill 诊断各 0/4 | [完整轨迹](research/workbench/experiments/eigenskill_real_skills/outputs/r271_controlled_diagnosis_eval.log) |
| 明确数值反馈校准，12 次 | 三组各 0/4 | [完整轨迹](research/workbench/experiments/eigenskill_real_skills/outputs/r271_value_feedback_calibration.log) |
| Qwen2.5-1.5B 参考模型，12 次 | 三组各 0/4 | [完整轨迹](research/workbench/experiments/eigenskill_real_skills/outputs/r271_qwen25_reference_calibration.log) |

五份日志均记录全部终态评分重放一致。这说明记录中的评分可重现，不能替代独立验收充分性证明。前两轮含预算分配、阶段数和动作接口混淆；后续三轮修复阶段额度相同，但诊断组多出 160-token 阶段，阶段额度之和并不相同，共享 5120 上限不等于成本相等。参考模型同时改变家族、训练、tokenizer 和模板，不能单独推断参数量因果效应。重复使用的开发任务不能视为独立确认集。四组试点日志还保留了阶段运行前的 token padding 断言失败、3 条协议记录及恢复记录；运行当时源码在各条 `protocol.runner_source` 中，不能用当前脚本倒推全部历史版本。

这些负结果支持停止在同几道题上继续提示微调，但没有证明提示方法普遍无效、0.8B 在所有修复任务上都处于能力地板，或 LoRA 是唯一可行路线。

## 代码与证据布局

| 路径 | 内容 |
|---|---|
| [`research/workbench/`](research/workbench) | 原始模型探针、真实 Skill 实验、任务、来源快照、结构化结果和主要协议报告；保留相对目录结构 |
| [`R271 开发项目`](research/workbench/experiments/eigenskill_real_skills/data/round271_development_projects) | 四领域 8 个作者开发项目；参考解和错误实现检查见配套数据与输出 |
| [`R271 隐藏验收`](research/workbench/experiments/eigenskill_real_skills/data/round271_hidden_checks) | 历史评分源码；归档后对合作者可见，后续不能再作为对这些读者保密的确认题 |
| [`research/skill_quant_pilot_20261102/`](research/skill_quant_pilot_20261102) | 128 个 episode 的 BF16/旧 GPTQ 工程试点，两版结果和环境限制 |
| [`research/legacy/early_training/`](research/legacy/early_training) | 早期训练、Hybrid、量化策略数据及过拟合审计；历史报告不代表当前认可的泛化结论 |
| [`research/legacy/rtx3090_snapshot/`](research/legacy/rtx3090_snapshot) | 独立保存的历史 3090 研究包文本证据与代码；包名和计划本身不证明实际使用了该设备 |
| 根目录原有 `train_python/`、`inference_cpp/`、`outputs/`、`docs/` | 原有 CSI、PTQ 与运行时研究原件；没有用新实验覆盖合并 |

合作者从 HTML 开始即可；复核数字时再进入对应代码和日志。所有调试过程没有重复堆进阅读入口。

## 使用与复核

无需 GPU 的归档检查：

```bash
python tools/check_research_snapshot.py
```

此检查解析归档 JSON/JSONL、核对最新日志的完成与聚合记录、检查关键源码语法及 HTML 自包含性；不执行模型代码，不重新验证功能成功率。两份历史 C++ 摘要含未转义 Windows 路径，原样保留并在索引列为格式异常，未计入机器可解析结果。

最新校准脚本已与原工具引擎放在一起。运行需要 CUDA Linux/WSL、可用的 PyTorch/Transformers 和本地模型权重；隔离器依赖 Linux user/mount/network/PID namespaces、`unshare` 与 `chroot`。MCP 历史锁定依赖见 [`round174_mcp_requirements.lock.txt`](research/workbench/experiments/eigenskill_real_skills/sources/round174_mcp_requirements.lock.txt)。`python -I` 单独不构成安全隔离。

可配置入口示例（会执行新的模型推理）：

```bash
python tools/run_r271_calibration.py \
  --experiment value-feedback \
  --model /path/to/Qwen3.5-0.8B \
  --output /path/to/new-run.log
```

入口只配置模型目录和新日志路径，调用归档脚本，不修改旧日志。原始脚本保留运行当时的路径、版本和调用方式；全库未验证为任意机器上一键复现。缺少底模 revision 或完整环境锁定的运行继续保留局限。

未提交模型权重、LoRA 文件、隐藏状态张量、权重差分、虚拟环境、缓存与重复交付包。部分机制分析需要另行取得对应张量，不能只凭 JSON 摘要完整复算。

## 历史材料的解释顺序

当前跨研究线状态以本 README 与 HTML 为入口；运行细节以冻结协议、源码和原始记录为准。旧报告中的猜想和完成度表述保留为历史记录，遇到后续审计修正应连同修正一起阅读。

原仓库首页保存在 [`docs/HISTORICAL_REPOSITORY_README_2026-06.md`](docs/HISTORICAL_REPOSITORY_README_2026-06.md)；其中“70/70 gates”等是早期工程口径，不是全部研究假说的成立率。此更新没有删除历史提交，也没有把仓库改为公开。
