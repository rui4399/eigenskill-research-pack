# R161：生成预算复查与跨家族准备

## 已完成的真实模型复查

Qwen3-0.6B BF16，官方聊天模板，关闭thinking，完整输入，生成预算从8提高到64 token；增加None条件。历史前2道语义题×4物理排列×7条件，共56条。无训练、无量化、无权重修改。

|条件|严格单字母正确/8|开头答案字母正确/8|正常EOS结束/8|预算耗尽/8|
|---|---:|---:|---:|---:|
|None|2|7|8|0|
|Format|3|6|8|0|
|Rules|4|8|8|0|
|完整Skill|2|8|8|0|
|Alternative|6|7|8|0|
|Length-control|8|8|8|0|
|Structure-control|7|8|8|0|

所有56条均正常EOS结束，没有预算耗尽。完整Skill条件的严格正确仅2/8，但开头字母8/8正确；与R160结果一致。因而R160观察到的格式与答案分离并非只由8 token预算造成。这里的开头答案字母属于选择题解析诊断，不能等同真实Agent执行成功。

只有2道历史原题，不能检验Skill收益、模型适配性或泛化。严禁将8个位置版本视为8道独立任务。此时不适合计算效果显著性。

## 实现与记录

`sources/round160_generation_protocol.py`现支持`--max-new-tokens`（默认64）、None、严格解析与开头字母解析、EOS结束及预算耗尽记录。旧R160数据不覆盖。原始结果为`outputs/round161_qwen3_generation64.jsonl`，来源与模板哈希、显存分配峰值见同名meta文件。PyTorch分配峰值约1.56GB，不是整机显存总量。

## 跨家族进展

已检查WSL模型目录及所查HF缓存，未发现新增两个checkpoint。WSL可用约909GB。已启动官方公开OLMo与SmolLM2固定revision下载，脚本为`sources/round161_fetch_models.py`，禁用认证，权重下载后核对LFS SHA256。下载进行中时不能宣称模型安装或运行成功；最终以各模型目录的`eigenskill_download_manifest.json`及实际推理为准。

## 下一步

完成新增权重校验后串行运行同题校准，确保五模型协议通过。再建设四Skill独立任务与客观执行评分，补齐长度/结构联合匹配控制并冻结关系标注。长期阶段与未完成门槛见`CROSS_FAMILY_RESEARCH_STATUS.md`。
