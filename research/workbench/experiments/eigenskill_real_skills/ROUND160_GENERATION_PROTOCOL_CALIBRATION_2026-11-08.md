# R160：完整文档与实际生成协议校准

这是历史题库前2道语义原题、每题4种物理排列的小批协议检查，不是独立复现。BF16，无量化，无训练，无权重修改。

使用官方聊天模板，完整文档不截断。主指标严格要求输出单字母；另列开头字母诊断，不能将后者包装成严格指令成功率。生成预算8 token，达到预算的长回答可能未结束，因此本轮不用于判断自由生成任务成功。

|模型|条件|严格正确/8|严格可解析/8|开头字母正确/8|最大提示token|
|---|---|---:|---:|---:|---:|
|round160_qwen25_generation_smoke|format|8|8|8|134|
|round160_qwen25_generation_smoke|rules|8|8|8|158|
|round160_qwen25_generation_smoke|full_document|8|8|8|2375|
|round160_qwen25_generation_smoke|alternative_document|7|8|7|984|
|round160_qwen25_generation_smoke|length_control|8|8|8|2376|
|round160_qwen25_generation_smoke|structure_control|8|8|8|1097|
|round160_qwen35_generation_smoke|format|8|8|8|125|
|round160_qwen35_generation_smoke|rules|8|8|8|149|
|round160_qwen35_generation_smoke|full_document|8|8|8|2455|
|round160_qwen35_generation_smoke|alternative_document|8|8|8|1016|
|round160_qwen35_generation_smoke|length_control|8|8|8|2456|
|round160_qwen35_generation_smoke|structure_control|8|8|8|1279|
|round160_qwen3_generation_smoke|format|3|4|6|117|
|round160_qwen3_generation_smoke|rules|4|4|8|141|
|round160_qwen3_generation_smoke|full_document|2|2|8|2358|
|round160_qwen3_generation_smoke|alternative_document|6|7|7|967|
|round160_qwen3_generation_smoke|length_control|8|8|8|2359|
|round160_qwen3_generation_smoke|structure_control|7|7|8|1080|

## 解释边界与后续

R159已修复输入截断，但沿用了选项全文平均概率评分，且Full只是450 token摘录。不能把它视为实际字母生成的完整文档能力评测。R160将这些协议因素显式分开。

当前完整文档与Alternative使用锁定的Superpowers 7.0.1本地文件，来源路径及SHA256见每模型meta文件。Length-control按模型token长度构造；Structure-control仅粗略保留Markdown形状，长度未严格匹配，不能独立识别结构因果效应。

下一步先冻结输出解析规则和足够的生成预算，增加None及长度与结构联合匹配控制，在开发校准题检查格式遵从。之后完成跨家族模型校准和独立任务冻结，再进行大规模行为比较。不得由本轮2题推断模型适配或Skill特异性。

已通过无需认证的官方Hugging Face元数据查询确认OLMo-2-0425-1B-Instruct及SmolLM2-1.7B-Instruct仓库可访问；尚未下载或运行这两个模型。
