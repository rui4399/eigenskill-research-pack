# R179：完整输入下的跨领域源码修复开发实验

## 主要结论

Qwen2.5-1.5B-Instruct BF16完成12次真实生成：六个R173已有开发项目，各比较None与domain_skill。None通过1/6，domain_skill通过0/6。完整输入、官方模板、输出解码及执行评分回放审计通过，无截断，无输出预算耗尽。

这不能作为“完整Skill损害能力”的证据。只有六个已有开发场景，一题出现成功状态变化，任务—Skill关系未经独立审核。R158撤回的长文档损害解释仍然撤回。

## 任务和协议

任务包括验证完成证据、测试覆盖证据、排序性质、分区性质、分页结果封装、参数验证。领域文档分别为完整verification-before-completion、property-based-testing、mcp-builder的SKILL.md，不包含链接资源。domain_skill仅表示作者指定领域，不表示已独立证明适用性。

提示包含任务、故障solution.py和公共回归测试。提交完整Python源码，允许原始文本或单个完整Python围栏，不允许额外说明。官方聊天模板，greedy，最多768新token，真实BF16，没有量化、训练、权重修改或激活干预。生成前保存任务、协议、参考和runner/template哈希清单。

实际提示331–2257 token，上下文预算8192；预留输出后最大3025，所有输入均通过容量断言。没有静默截断，12条均未耗尽生成预算。11条进入隔离执行，1条语法拒绝；进入执行不等于功能正确。执行使用R172命名空间执行器，该执行器并非经认证安全沙箱。

## 逐题结果

| 项目 | None | domain_skill | 主要失败表现 |
|---|---:|---:|---|
| verify-artifact-revision | 通过 | 失败 | Skill提交缺失字段触发KeyError |
| verify-suite-coverage | 失败 | 失败 | None错误接受空记录；Skill源码语法错误 |
| property-sort-oracle | 失败 | 失败 | 两者均错误使用去重后元素数量 |
| property-partition-oracle | 失败 | 失败 | None只比长度；Skill错误排除等于阈值元素 |
| mcp-pagination-envelope | 失败 | 失败 | content未返回要求的内容块列表 |
| mcp-argument-validation | 失败 | 失败 | None未检查输入类型；Skill自身顶层断言失败 |

配对差为−16.7个百分点；只有一个不一致对，双侧精确McNemar检验p=1。没有稳定退化证据。其余进入执行的失败提交都有具体运行或回归错误，不能将本轮概括成纯格式地板。也不能与R177/R178不同任务的成绩作受控协议改进比较。

## 审计与复查

12个唯一任务—条件组合、当前runner哈希、任务与参考快照、官方模板逐字重建、提示token数、输入容量、输出解码、成功及预算标记、执行结果精确重放全部通过。

生成前验证故障/人工正确/错误修复18次，另断言6个围栏正确实现通过。原validation只保存18次；本轮审计重新执行并保存四版本×六题=24次验证，均符合预期。人工验证不计模型成绩。

- 原始输出：outputs/round179_qwen25_project_repair.jsonl
- 生成前清单：outputs/round179_qwen25_project_repair.manifest.json
- 原始验证：outputs/round179_grader_validation.json
- 审计及24次验证：outputs/round179_audit.json
- 冻结生成器：sources/round179_project_repair.py
- 审计：sources/round179_audit.py

仓库根目录重放：

```powershell
wsl.exe python3 experiments/eigenskill_real_skills/sources/round179_audit.py
```

生成器拒绝覆盖现有输出；新模型需新路径和manifest，保留本轮原始数据。

## 证据边界与后续

六题都是作者编写的已有公共测试开发项目，独立审核0。不是外部基准、未见测试集或完整Skill工作流。MCP题是Python结构契约，不是实际MCP传输。本轮缺少长度、结构、短规则和Alternative控制，不能分离语义、长度与格式效应。

下一步冻结本批任务/参考/协议并加入第二模型家族；主要投入仍应转向可执行独立场景扩充和关系审核，避免同六题反复调参。96开发+64校准+256最终场景及H3/H4尚未完成。最终评估应隐藏测试、按场景簇分割；公共测试开发成绩不能代替正式收益。当前不恢复激活扫描与权重编辑。
