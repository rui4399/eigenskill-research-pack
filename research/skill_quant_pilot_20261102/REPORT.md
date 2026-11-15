# 本地试跑报告：E0验收与协议诊断

日期：2026-11-02。共完成128次episode：两个协议版本，各含BF16和旧GPTQ各32次。每配置为8个开发任务×4提示条件，单种子17。未启动320次试点或确认实验。

## 修正后的v2结果

|条件|BF16严格成功|旧GPTQ严格成功|
|---|---:|---:|
|none|3/8|0/8|
|short|1/8|0/8|
|full|1/8|2/8|
|irrelevant|2/8|3/8|
results-bf16-v2：总成功7/32；episode耗时合计38.2秒；峰值PyTorch已分配显存2.97GiB。
results-int4-v2：总成功5/32；episode耗时合计61.3秒；峰值PyTorch已分配显存1.18GiB。

## 观察与验收决定

v1频繁因Markdown代码围栏而非裸JSON失败。v2统一增加裸JSON要求，并覆盖完整GenerationConfig；已验证两精度配置完全一致。v1解码配置不同，不用于精度比较。

BF16 v2的F3-0无技能正确读取记录并提交13，完整技能却在读完后再次调用list_records，把args写成字符串。F4-0完整技能收到瞬时错误后将cursor改为retry；无技能使用start_cursor。两者都不符合接口。F2还存在单位换算错误。原始输出与工具返回完整保存，不能把所有失败归为格式。

加载、注入、模拟工具与日志已跑通，但恢复任务仍在地板，任务与评分验收门槛未通过。因此按设计停止扩量，本轮不能支持或否定量化改变技能收益的假设。

## 实际条件与限制

本机WSL Python3.10、PyTorch2.12.0+cu130、Transformers5.8.1，RTX5070 Laptop 8GB。BF16为本地Qwen2.5-1.5B-Instruct。旧GPTQ采用4bit/group128/symmetric/desc_act=false，实际加载TorchLinear；量化内核和attention实现未完全统一。旧产物的校准来源、底模revision尚未核实，不能据此估计纯量化因果效应。

仅每族两个手工开发实例，同任务跨版本复用，不能当128个独立样本。full约357–378tokens，含重复通用检查语句，未达到原设计400–700tokens；无关对照仍共享部分工具概念。这是框架冒烟材料，不能用于正式机制结论。工具观察通过user-role消息传递，尚非原生function calling。

v2提交评分要求已读取必需来源，防止猜中数字被误判成功。耗时未含加载与预热，显存为PyTorch allocator统计而非整卡占用，不能宣称量化加速。

## 下一轮具体修正

先补清楚cursor枚举与错误契约，将恢复拆为瞬时重试、分页、去重三个开发难度层；制作非重复技能和更独立的等长无关对照，并补评分器正反测试。另存v3协议后重新验收。正式量化对照需同源revision和独立校准清单；达到非地板门槛后再扩至每族10项。

## 保存产物

实验目录：D:/Desktop/量化/EigenSkill-Q/work/skill_quant_pilot_20261102。run_pilot.py为最终脚本；results-*.jsonl保留128次逐轮轨迹，manifest记录环境与解码，tasks.json和skills.json保存任务正文，summary.json保存统计。旧v1源码未单独快照，不能按当前源码逐字复现旧版本；后续应在执行前保存源文件快照。

实际模型与配置文件大小和SHA256已保存于artifact-hashes.json。
