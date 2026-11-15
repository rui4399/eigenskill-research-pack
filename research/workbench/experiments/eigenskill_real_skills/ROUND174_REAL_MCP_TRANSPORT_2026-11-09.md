# R174：真实 MCP stdio 客户端—服务器验收

本轮补上 R173 缺少的真实协议交互。使用 MCP Python SDK 1.30.0，通过实际子进程 stdio 连接完成三次会话，验证初始化、工具发现、工具调用、输入 Schema 拒绝和分页业务结果。三个实现版本的预期判定全部通过。没有模型推理，没有 Skill 条件比较。

## 环境与可复核执行

默认 WSL Python 没有 mcp 包，因此新建独立环境 `/home/rui/.venvs/eigenskill-mcp`，没有修改模型推理环境或现有 Desktop MCP 注册。SDK 及依赖安装完成，`pip check` 返回 No broken requirements found。完整依赖记录保存在 `sources/round174_mcp_requirements.lock.txt`。

```powershell
wsl.exe /home/rui/.venvs/eigenskill-mcp/bin/python experiments/eigenskill_real_skills/sources/round174_mcp_transport.py
```

服务仅通过子进程标准输入输出通信，不启动监听端口。这里执行的是本地人工编写代码，没有执行模型任意代码，未使用 R172 的命名空间执行器，不能宣称隔离模型服务已完成。

## 验收内容

客户端使用 SDK ClientSession 发起 initialize，确认 tools/list 返回一个 list_records 工具及预期输入 Schema；随后按 next_cursor 拉取每页两个记录，检查最终得到完整且顺序正确的五条记录，包括 Unicode。客户端有五次调用上限与游标循环检测，每次请求有超时，每个版本会话有整体超时。

三个非法输入分别为负游标、字符串游标和未知参数；三个版本都必须返回 isError，不能把非法参数视为正常成功结果。

| 实现版本 | 分页业务验收 | 工程验证是否符合预期 |
|---|---|---|
| buggy：第一页后总是返回空游标 | 失败，记录不完整 | 是 |
| gold：正确分页与结束游标 | 通过 | 是 |
| mutant：总是返回游标 0 | 失败，检测到循环且记录不完整 | 是 |

这里是一个分页场景的三个实现，不是三个独立语义任务。参数拒绝属于 SDK Schema 验证，不应归因为模型自行实现了边界处理。

## 证据与研究边界

`outputs/round174_mcp_transport_validation.json` 保存每个版本 initialize、tools/list 与各次 tools/call 的解析请求参数和响应、业务错误原因、SDK 版本及脚本 SHA256。它不是逐字节原始传输抓包。

当前四领域的开发基础已有 10 个 Python 项目，另有本轮一个实际 MCP 传输场景。它们尚未经独立场景审核，不能合并宣称完成正式基准；R167 的原始设计清单也没有因此自动完成。开发/校准/最终场景划分、未展示验收测试、预运行 Skill 关系审核及模型配对生成仍是待办。

下一阶段应把传输验收封装为候选服务器的评分入口，保持验收逻辑与候选实现分离，并补充真正的测试生成场景。在统一提交协议与独立验收冻结后，再运行多模型、真实 Skill 的配对条件。不使用人工正确实现的通过率代替模型表现，也不恢复权重编辑或激活扫描。
