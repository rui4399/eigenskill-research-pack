# R267 提交接口校准：冻结协议与运行说明

## 目的与边界

先判断能否把提交失败与功能失败分开测量，再开展 Skill 效用实验。本轮只比较接口，不提供 Skill，不测量 Skill 增益。

16道作者新编的简单函数校准题，暂按 debugging、verification、property、mcp 各4题分类。这些标签未经过独立审核，也不意味着解题必须使用对应 Skill。题目虽为新文件，但尚未证明与历史任务在语义家族上独立。不能称为外部独立基准。

两接口使用相同题干、函数签名、隐藏验收和生成预算，区别仅为提交指令；提交指令可能改变解题行为，因此接口差异不能直接解释为纯格式效应。

## 冻结定义

- Strict：原始 Python 源码，或恰好一个无围栏外文字的完整 Python 围栏。
- Canonical：恰好一个完整 Python 围栏，允许围栏外说明；原始无码围栏源码不符合该接口。拒绝多个围栏或不完整围栏，不补全、不修复、不选择代码块。
- 两接口共用 AST 静态限制和 R172 Linux 命名空间执行器。静态限制和隔离环境不构成安全认证。
- BF16，本地真实预训练权重，贪心生成，每条最多768个新token。上下文预算为模型配置与8192的较小值，所有提示在加载权重前验证。禁止静默截断。
- 16题 × 2接口 × 2模型 = 64次生成。同题接口顺序确定性交替，不是随机重复试验。
- 四指标均使用16题为分母：格式与静态政策有效；进入隔离执行；成功导入 solution.py；全部隐藏断言通过。
- 成功导入仅表示模块初始化成功，不表示任务功能正确。超时、生成预算耗尽和错误输出均保留。
- 提供逐题严格接口到Canonical接口的成功转换，不将接口记录当成独立语义样本。校准结果不用于确证性显著性声称。

## 版本与证据

`data/round267_protocol_calibration_v2.json` 为实际冻结清单，包含源码SHA。v1是首次运行在依赖导入处失败前留下的草稿，没有模型生成；保留追溯，不用于结果。

`sources/round267_protocol_calibration.py` 在已存在且内容不一致的冻结清单处报错；生成文件采用排他创建，拒绝覆盖。修改协议或重跑时需另建版本，不能修改已冻结成绩。

现有R251 JSONL、原始评分和报告均不重写。OLMo旧输出的语法诊断只读、不执行生成代码、不重评分。

## 本地运行

运行环境为WSL Ubuntu-22.04的系统 python3；原先两个baseline venv未安装torch，不用于本批次。实测系统环境具有PyTorch 2.12.0+cu130、Transformers 5.8.1和CUDA。

```bash
cd /mnt/c/Users/18042/Documents/ChatGPT/skills/experiments/eigenskill_real_skills
python3 sources/round267_protocol_calibration.py
python3 sources/round267_protocol_calibration.py --model Qwen3.5-0.8B --preflight
python3 sources/round267_protocol_calibration.py --model OLMo-2-0425-1B-Instruct --preflight
# 以下生成命令只在对应输出文件尚不存在时运行
python3 sources/round267_protocol_calibration.py --model Qwen3.5-0.8B --run
python3 sources/round267_protocol_calibration.py --model OLMo-2-0425-1B-Instruct --run
python3 sources/analyze_round267_protocol.py
```

模型缓存位于 `/home/rui/models/`，仅加载本地文件。自检64次隔离执行是标准答案/故障版本测试，不是模型推理结果。

## 后续门槛

先审视两模型每个领域的成功/失败转换，以及地板、天花板和格式障碍。简单函数题成功不能推断复杂项目任务已经可测。确定接口后，另建独立的适中难度项目校准批次，在运行前冻结提取与评分。

现有90题保留开发集身份。至少两名独立审核者对模型结果盲法审核任务–Skill关系，特别区分无关与冲突；当前自动化自检不能替代这项人工审核。通过可测量性与语义审核后，才启动跨家族真实Skill效用验证。隐藏状态、激活和权重编辑继续暂停。

本文件是实现与运行记录，不声称第三方预注册。实验源码与清单在首条生成前已绑定；本说明在运行期间整理。
