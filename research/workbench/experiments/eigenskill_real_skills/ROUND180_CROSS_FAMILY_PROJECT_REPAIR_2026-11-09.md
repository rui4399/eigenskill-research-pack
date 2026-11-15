# R180：冻结六项目源码修复的第二模型家族比较

## 结果

新增SmolLM2-1.7B-Instruct BF16真实生成12条，与R179 Qwen2.5-1.5B-Instruct使用相同六个开发项目、相同提交协议及完整参考文档；分别使用官方模板。没有量化、训练、权重编辑或激活干预。

| 模型 | None成功 | domain_skill成功 | None进入执行 | domain_skill进入执行 | 输出预算耗尽 |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-1.5B | 1/6 | 0/6 | 6/6 | 5/6 | 0/12 |
| SmolLM2-1.7B | 0/6 | 0/6 | 4/6 | 0/6 | 0/12 |

两个模型合计24次生成，仍只有六个语义开发场景。不是24个独立任务，没有新测试集或独立适用性审核，不支持模型家族因果归因，也不支持完整Skill损害能力的总体结论。

## 失败内容

Smol完整Skill六份提交全部未通过静态提交验收：verification-suite复制importlib/pathlib测试脚手架，其他多份在围栏外附加解释或使用多个代码块。None四份通过验收并实际执行，但均有功能错误：空测试记录被当作通过、排序只检查单调性不检查元素保持、分区只检查数量、参数检查缺少类型保护。None另外两份因非法导入或多块输出拒绝。

原协议允许原始源码或恰好一个完整Python围栏，不允许解释。没有在看到结果后修改协议或回填成绩。静态拒绝意味着完整Skill组未进入功能评分，不能据此声称其中全部修复逻辑都错误。None进入执行的四份则确实未通过公开回归测试。

公共测试随输入展示，模型有复制测试脚手架到solution.py的倾向。这是值得单独处理的任务呈现问题，但不能事后改写本轮成绩。后续任何接口版本都应另设开发校准任务、预先固定协议，并保留旧数据。

## 输入及评分审计

Smol提示389–2638 token，预留输出768，使用8192上下文预算；最长预留总长3406。没有输入截断，没有输出预算耗尽。生成前清单保存了完整任务、协议、参考、runner及模板SHA256。

审计通过：12个唯一任务—条件组合，runner未变，跨R179任务/协议/参考逐字一致，官方模板重建，输入token计数与容量检查，输出token解码，成功及预算标记，全部评分重放一致。人工故障/正确/错误修复/围栏正确四版本×六题共24次执行均符合预期；不计入模型成绩。

执行器沿用R172的命名空间环境，不是经认证安全沙箱。MCP项目只检查Python封装和参数契约，不是实际MCP服务交互。完整Skill仅SKILL.md，不包含其链接资源。

## 研究判断与下一步

这批跨模型结果确认：真实模型可以在当前入口提交源码，但输出契约与任务功能仍同时构成地板。暂没有足够可靠的Skill行为收益用于H2适配建模，更不能启动H3收益预测或H5内部机制解释。

不再围绕六题追加层位、强度或措辞扫描。后续应优先扩充真实可执行场景，分开任务说明与评测脚手架、冻结输出契约，并在生成前完成适用关系标注。继续保留None、结构控制、四种完整Skill，而不是把领域指定条件直接视为经审核Correct。正式开发96/校准64/最终256场景、五到八模型矩阵仍未完成；本轮不是这些交付物的替代。

## 材料与复查

- outputs/round180_smol_project_repair.jsonl：12条原始输出
- outputs/round180_smol_project_repair.manifest.json：生成前冻结清单
- outputs/round180_audit.json：逐条回放及24次人工实现验证
- outputs/round180_cross_model_comparison.json：跨模型条件统计
- sources/round180_project_repair.py：冻结生成器
- sources/round180_audit.py：审计脚本
- sources/round180_compare.py：比较脚本

仓库根目录执行：

```powershell
wsl.exe python3 experiments/eigenskill_real_skills/sources/round180_audit.py
wsl.exe python3 experiments/eigenskill_real_skills/sources/round180_compare.py
```

原生成器拒绝覆盖已有输出，重放评分不重新运行模型。
