# R241：提交边界契约核验与完整批次分析准备

## 实际核验

冻结R240清单、R230源清单及runner SHA均匹配。四题之外的所有任务保持相同；参考Skill文本相同。四题的错误源码及公开测试逐字符等于原CASES，任务/源码/测试SHA保持一致。

真实执行12次评分：四份gold全部通过，四份buggy及四份mutant全部失败。没有重评分任何模型输出。评分器SHA仍为6aea9e65f6e88f37c9325606d5299a11998fafd8022529dd1fce2923084921e7。详细执行记录：outputs/round241_boundary_contract_audit.json。

sources/round241_boundary_analysis.py已编译并导入验证，核验完整80条唯一键、冻结runner/清单SHA、预检任务元数据、输入预算及成功标记；分析保留所有失败。实际以当前18条不完整数据调用，按预期拒绝，未生成分析报告。尚未运行完整结果分析。

## 边界与下一步

当前Qwen3.5原session12749保持运行，尚未完成。观察到一条tenant-cache在systematic-debugging边界条件下通过公开验收，但输出还夹带额外辅助函数。公开测试通过只代表所执行契约通过，不保证全部语义场景正确；不能据单条输出认定Skill特异性或提示边界已解决。已冻结批次不因此改评分或筛掉记录。

完整80条且原进程正常退出后执行：

```powershell
wsl -d Ubuntu-22.04 -- python3 experiments/eigenskill_real_skills/sources/round241_boundary_analysis.py --model Qwen3.5-0.8B
```

之后才串行运行SmolLM2的R240协议。仍以四语义题为样本边界，不把40组重复条件配对当独立任务。此开发诊断不替代长期计划中的96开发/64校准/256最终独立场景，也不直接恢复R63/R64长文档比较。
