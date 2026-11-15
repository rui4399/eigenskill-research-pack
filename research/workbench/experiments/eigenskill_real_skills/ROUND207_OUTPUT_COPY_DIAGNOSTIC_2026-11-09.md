# R207：SmolLM2 输出复制标记诊断

只读取已完成的220条公开开发记录，不重评分、不修改冻结输入。

| 条件 | 记录 | 严格成功 | 执行前拒绝 | 复制测试标题 | 含solution. | 标题且拒绝 |
|---|---:|---:|---:|---:|---:|---:|
| none | 22 | 0 | 2 | 2 | 2 | 2 |
| format-control | 22 | 0 | 1 | 1 | 1 | 1 |
| systematic-debugging | 22 | 0 | 21 | 1 | 19 | 1 |
| verification-before-completion | 22 | 0 | 20 | 9 | 18 | 9 |
| property-based-testing | 22 | 1 | 12 | 4 | 7 | 4 |
| mcp-builder | 22 | 1 | 9 | 3 | 7 | 3 |
| structure-control:systematic-debugging | 22 | 0 | 19 | 11 | 13 | 11 |
| structure-control:verification-before-completion | 22 | 0 | 8 | 6 | 8 | 6 |
| structure-control:property-based-testing | 22 | 0 | 7 | 5 | 5 | 5 |
| structure-control:mcp-builder | 22 | 0 | 16 | 7 | 9 | 7 |

“复制测试标题”是原始输出含完整字面标题；“含solution.”只是模块引用标记，不能一律判为错误。两列可能重叠。
这些统计显示输出契约失败的候选表现，不能证明Skill引起复制，也不能把删除这些内容后的潜在答案算作成功。
每条件只有22道公开开发场景，没有独立最终测试；保留原严格评分和全部原始输出。

原始文件SHA256：`a8baa8297c2af3b6ebea6cb4fcb2cbe2ede25ca244b9dcbe4b92a1fe55444d3e`。逐条标记见outputs/round207_output_copy_diagnostic.json。
