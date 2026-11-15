# R265：90题场景独立性审核的词面复核线索

本轮实际运行sources/round265_overlap_triage.py，退出0。只读取未来R260任务契约与R243作者候选族，不读取任何模型结果。对90题的4005个无序任务对计算任务要求词集合的IDF加权Jaccard相似度，输出每题最近三项，共270行人工复核线索；全部review_status=pending。没有修改任务、关系、场景分组或数据划分。

## 实际结果与读回

outputs/round265_overlap_triage.json保存清单、候选族及CSV的SHA与方法限制。data/round261_relation_review/lexical_neighbors_r265.csv可直接用于人工复核。脚本写后读回及独立PowerShell Import-Csv均确认270行；未来清单仍90题，作者domain计数debugging24、verification22、property22、mcp22。域标签不是独立审核后的Relevant标签。

12道新增任务尚无旧候选族。词面排序最高的任务对是property-bipartite-perfect-matching与property-topological-order，相似度0.35786；两者是否属于不同语义场景仍需审核。mcp-local-argument-presence与mcp-local-oneof-selector相似度0.21623，也应对照契约复核。旧题中debug-half-open-overlap与property-interval-union跨作者族相似度约0.28，提示旧分组也值得复核。

这些数值不是重复率，更不是语义相同或独立的概率。算法不理解任务；低词面相似不排除共用算法，高相似也可能仅是相同技术词。不能据此合并或拆分场景，不设置“通过独立性”的阈值。任务要求以外的代码和测试不参与该相似度，故遗漏结构性重叠是已知限制。独立审核仍为0，90作者题不能算作90独立场景。

## 运行中实验

本轮两次实际轮询14941均确认原Qwen3.5-0.8B会话仍在生成，最近到debug-numeric-version的none条件。未重启、未并行加载模型，未改冻结输入、评分器或运行器。最新完整性快照仍R264的579条，最新实际评分重放仍522条473次执行0差异；新轮询输出不是额外全量审计，不据此发布总体效应。

长期目标未完成。后续仍需完成当前780条批次及终态三步核验，独立审核任务关系/场景族，建设校准和最终测试，并串行推进其余模型。此批新开发任务不是R63/R64原题的协议恢复。
