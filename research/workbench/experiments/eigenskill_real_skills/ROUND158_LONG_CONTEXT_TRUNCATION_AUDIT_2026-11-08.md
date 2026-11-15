# EigenSkill R158：长文档截断与评分协议审计

日期：2026-11-08。证据：`outputs/round158_truncation_audit.json`，`sources/audit_round64_truncation.py`，原始 R60–R64 guard、`run_round59_behavior.py`、`run_round63_structure_control.py`。

## 结论

R63/R64 的长文档组与短文档组没有接受同一完整题目及同一答案评分过程。先前把 Full、Wrong、Length-control、Structure-control 的约30%正确率解释为长上下文干扰或注意力竞争，现予撤回。该结果首先是输入和评分协议失效。旧报告保留供追溯，不应作为长文档能力结论引用。

| 模型与条件 | 截断 | 完整保留四选项 | 保留末尾答案指令 | 最短候选评分 token |
|---|---:|---:|---:|---:|
| 三模型各自，Format 与 Rules（每组96条） | 0/96 | 96/96 | 96/96 | 完整，均值约6.2 |
| Qwen3-0.6B、Qwen2.5-1.5B，各自四种长条件（每组96条） | 96/96 | 4/96 | 0/96 | 1 |
| Qwen3.5-0.8B，四种长条件（每组96条） | 96/96 | 0/96 | 0/96 | 1 |

例如 Qwen3 的首条 Full 提示原本543 token，被截为511 token，末尾停在选项 B 的句中。选项 C、D 及“Return exactly one uppercase option letter”均未进入模型；答案候选原本8–18 token，仅评分首 token。模型实际看到的输入无法完成原问题。

R60–R62 的 guard 指向 `run_round59_behavior.py`，它与 R63 脚本具有同样的 `truncation=True, max_length=max_length-1` 与候选裁剪代码。故其长条件比较同样受此协议风险影响；本次逐条 token 重建仅覆盖 R63/R64，不把 R60–R62 的每条计数冒充已逐条审计。

R82/R85 的 guard 也指向 R63 评分器。其 Format 对 Rules 的短条件比较未被本次 R63/R64 的长条件统计直接推翻，但必须用对应任务重建长度再确认。R82/R85 中 Full 等长条件不能作为有效对照沿用。

## 修复与复现

`run_round63_structure_control.py` 现先编码完整提示与四个完整候选；若 `prompt_tokens + max(answer_tokens) > max_length`，直接抛错，绝不静默截断。默认上限改为1024，每条结果记录提示及候选 token 数。此改动尚未重新运行 GPU，故当前没有修复后的行为结果；旧 JSONL 不会自动变为有效结果。

在 WSL 中可运行：

```bash
cd /mnt/c/Users/18042/Documents/ChatGPT/skills
python3 experiments/eigenskill_real_skills/sources/audit_round64_truncation.py
python3 run_round63_structure_control.py --model /home/rui/models/Qwen3.5-0.8B --tasks experiments/eigenskill_real_skills/outputs/round48_independent_holdout_four_positions.json --full-skill /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/systematic-debugging/SKILL.md --wrong-skill /mnt/c/Users/18042/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/verification-before-completion/SKILL.md --out experiments/eigenskill_real_skills/outputs/round158_qwen35_fixed.jsonl --max-length 1024
```

后续独立任务与规则选择实验必须先通过完整输入断言，并按语义任务簇计算区间。Wrong 在本研究中实为 `verification-before-completion`，宜称 Alternative Skill。
