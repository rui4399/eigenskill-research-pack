# 第22轮：跨Skill选择性激活探索实验

本轮本地运行Qwen3.5-0.8B BF16；真实systematic-debugging与verification-before-completion Skill。无量化、训练或权重修改。

## 设计与样本

按场景簇分离源、校准、测试；每条原题真实轮换四种选项物理行序。固定第23个block输出的末端提示状态，所有方向按锁定epsilon乘目标状态范数等幅注入。
Debugging测试12条实例、4个场景簇；Verification测试15条实例、5个场景簇。每簇3条近似实例，不可把12或15条实例、四种位置版本当作完全独立任务。

源题、测试题均来自既有内部题库，该题库用于过历史研究。这是探索性复测，不是全新外部独立确认。
校准网格 {'0.01': -0.02083333333333337, '0.03': 0.0, '0.06': -0.02083333333333337, '0.1': -0.02083333333333337}，锁定epsilon=0.03。

## 行为矩阵

| 注入方向 | Debugging任务平均正确率 | Verification任务平均正确率 |
|---|---:|---:|
| baseline | 35.4% | 53.3% |
| systematic-debugging | 37.5% | 51.7% |
| verification-before-completion | 37.5% | 53.3% |
| common | 37.5% | 51.7% |
| 100随机方向均值 | 37.1% | 52.3% |

交叉选择性交互 I = (A方向−B方向，在A任务) − (A方向−B方向，在B任务) = +1.7 pp；按场景簇重采样的95%区间 [-4.6,+7.9] pp。

每个方向相对基线的绝对增益：

- systematic-debugging任务：A +2.1 pp，B +2.1 pp，shared +2.1 pp。
- verification-before-completion任务：A -1.7 pp，B +0.0 pp，shared -1.7 pp。

## 限制

交互指标与绝对收益须共同解释。少量场景簇造成宽区间；题库内部构造、四选一评分和同簇近似实例限制泛化。随机向量不是最强语义对照，另一真实Skill方向才是核心对照。本轮没有客观无选项任务，也没有达到每类32道独立测试原题的目标，因此任何正值均不能称为确认性Skill特异证据。

## 逐场景A方向减B方向（pp）

| 任务Skill | 场景簇 | A−B |
|---|---|---:|
| systematic-debugging | migration-gate | +0.0 |
| systematic-debugging | minimal-repro | -8.3 |
| systematic-debugging | range-inclusion | +8.3 |
| systematic-debugging | repro-log | +0.0 |
| verification-before-completion | ordinal | +0.0 |
| verification-before-completion | prompt-contract | +0.0 |
| verification-before-completion | rounding | +0.0 |
| verification-before-completion | suite-scope | +0.0 |
| verification-before-completion | test-autoload | -8.3 |
