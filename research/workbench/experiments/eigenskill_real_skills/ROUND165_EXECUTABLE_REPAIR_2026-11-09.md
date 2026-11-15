# R165 固定测试的表达式修复开发实验

Qwen2.5-1.5B-Instruct，真实预训练模型，BF16，greedy；未训练、未量化、无权重或激活编辑。8个新编开发场景，每场景6条件，共48次生成。所有任务属于小型调试表达式修复，不代表完整代理任务，也不是外部独立基准。

## 主要结果

| 条件 | 严格JSON且行为通过 | 去围栏诊断 |
|---|---:|---:|
| none | 2/8 | 4/8 |
| format | 0/8 | 1/8 |
| systematic-debugging | 0/8 | 4/8 |
| verification-before-completion | 0/8 | 4/8 |
| property-based-testing | 0/8 | 2/8 |
| mcp-builder | 4/8 | 4/8 |

## 逐题严格成功矩阵

| 场景 | None | Format | Debug | Verify | Property | MCP |
|---|---:|---:|---:|---:|---:|---:|
| dev165-page | 0 | 0 | 0 | 0 | 0 | 0 |
| dev165-clamp | 0 | 0 | 0 | 0 | 0 | 0 |
| dev165-discount | 1 | 0 | 0 | 0 | 0 | 1 |
| dev165-temperature | 0 | 0 | 0 | 0 | 0 | 1 |
| dev165-midpoint | 0 | 0 | 0 | 0 | 0 | 0 |
| dev165-expiry | 1 | 0 | 0 | 0 | 0 | 1 |
| dev165-ceildiv | 0 | 0 | 0 | 0 | 0 | 0 |
| dev165-inside | 0 | 0 | 0 | 0 | 0 | 1 |

## 预先固定的验收与协议审计

8个场景：分页上界、区间裁剪、折扣比例、温度换算、中点、过期边界、向上整除、闭区间判断。每题3至5个固定输入，生成前已冻结预期输出。评分执行受限AST解释器，没有执行模型提供的任意Python程序。只支持数值、现有变量、有限算术、比较、条件表达式和min/max。不同表达式可通过相同行为测试；通过有限测试不等于形式正确性证明。
评分器在推理前通过40项检查：参考修复、等价修复、原错误、禁止调用和错误类型。原错误必须至少违反一个固定测试。严格JSON为主指标；去围栏诊断不替代主指标。
原始48条唯一记录已重计token、重解码输出、验证完整Skill和任务后缀哈希、重放评分。提示token范围：[95, 2358]；256-token预算耗尽：0；全部EOS：True。

## 解释边界与下一步

这轮是评分器开发，不是R159历史任务的独立复现。只有8个研究者编写的简单调试场景，不能推断总体收益、稳定交互或内部机制。没有按结果修改测试；非目标文档只称Alternative，尚未独立审定其相关性。长度和结构联合匹配仍缺。应先扩充并独立审查场景、适用性和难度，再进行多模型比较；不得以本轮小样本开启权重编辑。

## 文件与复现

任务/评分：sources/round165_expression_tasks.py；冻结任务：data/round165_expression_development.json；原始记录：outputs/round165_qwen25_expression.jsonl；审计：outputs/round165_audit.json。
实验根目录运行：`python3 sources/round163_run_open.py --model /home/rui/models/Qwen2.5-1.5B-Instruct --task-module round165_expression_tasks --cross-controls --out outputs/round165_qwen25_expression.jsonl`。已存在输出拒绝覆盖。
审计生成报告：`python3 sources/round165_analyze.py`。

## 本轮具体判断

MCP文档严格成功4/8，高于None的2/8，但去围栏后两者均为4/8。Debugging与Verification严格成功均0/8，去围栏后也均4/8。条件差异涉及输出契约遵循，不能据此宣称MCP提高调试能力或Debugging破坏修复推理。仅8题，不作确证性显著性结论。
