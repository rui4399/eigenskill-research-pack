# R251：验收v2真实模型行为实验（运行中）
## R251：启动绑定R250验收v2的真实行为批次
本地WSL确认CUDA可用，设备NVIDIA GeForce RTX 5070 Laptop GPU。新运行器sources/round251_acceptance_behavior.py对Qwen3.5-0.8B完成780项完整提示/官方模板/哈希一致性预检，随后实际加载BF16权重并开始生成。当前原会话14941仍在运行，已核验真实JSONL记录及执行错误，未完成780条；不得发布完整成功率、不得重启或并发GPU批次。输出outputs/round251_Qwen3.5-0.8B_acceptance_behavior.jsonl，伴随.manifest.json。绑定清单SHA799ef816f0e0b3c8895ded3c371397c74c4cd04c4d7e804271d1ed0bf3e2d139，78题十条件、768输出预算、超限即拒绝，评分使用v2逐题验收。公开开发任务，适用性与独立性未审核，非未见复现，不解决R63/R64历史比较。下一步继续轮询同一session14941，终态后核验780条完整性并按任务配对分析。长期目标active。
