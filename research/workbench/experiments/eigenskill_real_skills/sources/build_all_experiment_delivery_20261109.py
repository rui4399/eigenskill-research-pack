from pathlib import Path
import json, hashlib, csv, re, zipfile

W = Path('/mnt/c/Users/18042/Documents/ChatGPT/skills')
R = W/'experiments/eigenskill_real_skills'
O = R/'outputs'
D = W/'deliverables/2026-11-09_all_experiments'
D.mkdir(parents=True, exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
cross=json.loads((O/'r251_qwen35_olmo_cross_model.json').read_text())
verified=[]
for model, prov in cross['provenance'].items():
    paths={'raw_sha256':O/f'round251_{model}_acceptance_behavior.jsonl',
           'audit_sha256':O/f'round252_{model}_integrity_snapshot.json',
           'replay_sha256':O/f'round251_{model}_grader_replay_780.json',
           'analysis_sha256':O/f'round251_{model}_paired_analysis.json'}
    for k,p in paths.items():
        assert sha(p)==prov[k], (p,k)
        verified.append({'file':str(p.relative_to(W)),'sha256':sha(p)})
assert sha(R/'sources/r251_cross_model_analysis.py')==cross['analysis_script_sha256']
new='''# R251 当前批次终结报告：OLMo 完成与两模型比较

日期：2026-11-09。当前批次已完成；本报告没有启动新的 GPU 实验。

## 实际完成量

OLMo-2-0425-1B-Instruct 使用真实预训练模型、BF16、官方聊天模板、greedy 解码，输出上限 768 token。78 个任务 × 10 个条件，780 条记录全部完成。输入完整性审计通过；780 条评分逐条重放，零评分差异。5 条进入隔离执行，775 条在提交检查阶段被拒绝，5 条执行也未通过验收。全部条件均为 0/78。不能把这一结果解释为模型完全没有目标能力：当前严格提交协议具有严重的合规瓶颈。

None 条件 75 条拒绝、3 条执行失败；Format 条件 76 条拒绝、2 条执行失败；其余八条件各 78 条拒绝。19 条触及输出上限标记，不等于 19 条输入截断。

## 与已完成 Qwen3.5-0.8B 的配对比较

| 条件 | Qwen3.5 成功数 / 78 | OLMo 成功数 / 78 |
|---|---:|---:|
| None | 4 | 0 |
| Format | 7 | 0 |
| systematic-debugging | 9 | 0 |
| verification-before-completion | 6 | 0 |
| property-based-testing | 3 | 0 |
| mcp-builder | 9 | 0 |
| Debugging 结构控制 | 5 | 0 |
| Verification 结构控制 | 4 | 0 |
| Property 结构控制 | 4 | 0 |
| MCP 结构控制 | 5 | 0 |

Qwen 的 780 条重放中，700 条隔离执行、80 条提交拒绝，零评分差异。模型公共验收成功率仍处于低水平。

两个模型相对 Format 的 Skill 增益之差（Qwen−OLMo）：Debugging +2.56 pp，95% 区间 [-4.88,9.09]；Verification −1.28 pp，[-9.33,5.88]；Property −5.13 pp，[-11.36,0]；MCP +2.56 pp，[-5.26,10.45]。没有一个区间排除零。区间为探索性、逐项区间，没有多重比较校正。

78 个作者构造任务归入 50 个候选场景族，未通过独立语义审查。候选族 Bootstrap 不能替代独立任务来源。2×4 双中心交互矩阵的秩至多为 1 是数学限制，不是能力空间发现。OLMo 的全零地板尤其限制跨模型机制解释。

## 当前结论

本批次没有建立稳定 Skill 收益或 Skill 特异机制。它建立了可追溯的完整输入记录和评分重放，也揭示了严重提交合规瓶颈。应先在独立校准集修复接口、检查验收覆盖率，再冻结正式协议；不应继续扫描激活层位或用当前开发题挑选最优规则。

当前批次没有量化、训练、修改权重或实施激活干预。历史项目曾有训练和权重编辑，不能据此描述整个项目从未训练。
'''
(R/'R251_OLMO_COMPLETE_CROSS_MODEL_REPORT_2026-11-09.md').write_text(new,encoding='utf-8')

# Include every pre-existing Markdown document, including task/readme/skill records.
# This intentionally provides wider coverage than the report-only index.
docs=sorted(p for p in W.rglob('*.md') if 'deliverables' not in p.relative_to(W).parts and not any(x in p.parts for x in ['.git','node_modules','.venv','__pycache__']))
reports=[p for p in docs if p.parent==R or p.name in ['skill_compatibility_weight_adaptation_report.md','README_real_model_experiment.md'] or (p.parent==W/'eigenskill_real_skills')]
index=[]
for p in docs:
    txt=p.read_text(encoding='utf-8-sig',errors='replace')
    title=next((x.lstrip('# ').strip() for x in txt.splitlines() if x.startswith('#')),p.stem)
    nums=sorted(set(int(n) for n in re.findall(r'(?:ROUND|Round|round|R)(\d+)',p.name)))
    index.append({'path':str(p.relative_to(W)), 'title':title,'bytes':p.stat().st_size,'sha256':sha(p),'rounds':','.join(map(str,nums)),'scope':'report_or_status' if p in reports else 'supporting_document'})
with (D/'文档清单_SHA256.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(index[0]));writer.writeheader();writer.writerows(index)
(D/'文档清单_SHA256.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
with (D/'全部本地报告与文档_原文合订本.md').open('w',encoding='utf-8') as f:
    f.write('# EigenSkill 全部本地报告与文档原文合订本\n\n编制日期：2026-11-09。原文为历史记录，旧结论可能被后续审计撤回；请先阅读总汇报。文件名轮次不是 GPU 实验计数。任务说明、Skill 文本及旧合订本均保留并标注来源；旧合订本可能与独立报告重复，不能据篇幅计数。\n\n')
    for i,(p,entry) in enumerate(zip(docs,index),1):
        f.write(f'\n\n---\n\n# 文档 {i}：{entry["title"]}\n\n来源：`{entry["path"]}`\n\nSHA256：`{entry["sha256"]}`\n\n')
        f.write(p.read_text(encoding='utf-8-sig',errors='replace'))
        f.write('\n')

summary='''# EigenSkill 全量实验总汇报与证据重评级

编制日期：2026-11-09。覆盖本工作区已保存报告、历史审计、当前 R251 两模型批次及后续数据准备记录。本文是研究解释层；完整历史原文、路径、哈希及逐轮索引见配套合订本和清单。历史报告中的数值属于历史记录，除本次明确完成的哈希绑定与 R251 审计外，不宣称本次重新执行所有旧实验。

## 一、先给出当前研究判断

研究问题仍然成立：真实 Skill 的工作规则能否帮助真实预训练模型完成任务，何时有效，能否预测适配性？但目前不能声称已经找到稳定 Skill 专属向量、低维能力空间、可复用神经电路或可靠权重编辑方法。多轮实验积累的最大价值，是逐步识别了任务泄漏、选项位置、输入截断、评分边界、公共测试覆盖和提交格式等混淆。

当前最可靠的新事实是：R251 两模型各 780 条真实生成均已完成；输入审计和评分重放齐备，重放无差异；行为成功率偏低，OLMo 更主要受提交协议阻塞。当前数据不支持稳定目标收益，也不支持模型–Skill 特异机制。

这与“所有 Skills 都没有用”是不同命题。低成功率、窄任务范围和接口瓶颈限制了否定结论；历史局部正信号同样受到小样本、重复探索和协议缺陷限制。

## 二、实验对象与概念边界

项目经历四次对象变化：Skill 文本引起的隐藏状态差异；固定方向与权重编辑；模型×Skill×任务行为交互；完整输入和可执行验收下的真实任务成功。不要把这四种指标合为一个能力指标。

真实预训练模型不等于所有任务都是真实外部基准。作者按 Skill 规则构造的探针是受控任务，不能自动代表广泛场景泛化。目录中数百个 Skill 文件和大量排列组合代表覆盖或计算规模，不代表数百种能力已获验证。循环排列的四个版本也不是四个独立语义问题。

## 三、早期权重适配：存在局部收益，但有重建与样本限制

早期 SmolLM2-360M-Instruct 架构实验使用合并模型减去旧 LoRA 差分重建基座，涉及 224 个模块，重建闭合误差最大约 0.001904、均值约 0.000705，不能保证与官方原始检查点逐位一致。mcp-builder 有 25 道训练题、15 道改写留出题和 8 道通用题。LoRA r=8、alpha=16，合并 FP16，相对权重差 L2 约 0.0003753。

目标条件基线 2/15，两个随机种子训练后 7/15、6/15，无 Skill 训练控制 3/15。无 Skill 条件 5/15 降至 4/15，错误 Skill 3/15 至 4/15，通用题约 2/8。这是小规模工作流分类代理任务，不是端到端 MCP 工具使用。历史出现的泄漏版本不可纳入有效验证。此结果值得保留为训练适配的探索线索，不能推导为固定 Skill 方向机制。

## 四、等权重范数编辑与过程表征阶段

约 36 道题的等相对 Frobenius 范数（约 4%）编辑中，基线无 Skill 80.6%、正确 Skill 58.3%；Primary remove 77.8%/52.8%；Placebo remove 80.6%/58.3%；Random remove 77.8%/58.3%；Primary add 88.9%/58.3%。Primary 放大没有提高正确 Skill 条件。每题约 2.78 pp，小样本限制解释。

等权重范数并不保证等实际模块输出扰动：未来若恢复权重实验，必须同时记录 ΔW 范数、真实输入上的 ΔWh 范数、目标与非目标行为，而不能只用编辑参数大小判断公平。

R12 对 systematic-debugging 和 verification-before-completion 的三个过程阶段分析，正确与错误 Skill 相对无 Skill 的变化方向余弦约 0.963、0.939、0.937。它说明共同上下文响应很强，不足以证明共同工作机制。R13 引入格式控制值得保留，但仅两种 Skill 取均值后残差互为负数是代数恒等式，不能据此声称独立特异子空间。

## 五、扩展 Skill 库与多模型行为矩阵

扩展到数百份真实 Skill 文档是资源建设；三模型×十 Skill×24 任务得到 30 个单元、720 个逐题配对差值，是候选交互筛查。相同 Skill 在模型间收益反向提示适配性可能存在，但模型总体利用参考文本能力、Skill 主效应、任务相关性都可能解释差异。

应使用双中心交互 I_ms=Δ_ms−模型均值−Skill 均值+总均值，并区分 Relevant、Irrelevant、Conflicting。三模型交互矩阵秩至多 2，是模型数量给出的数学上界，不能成为低秩能力理论的证据。

V3 中 project-tracker 在三个模型的 12 道题上分别多对 1、2、3 道，支持跨模型有效性的候选，尚非稳定机制。caveman 与 shadcn 的方向或收益幅度不一致；任务分布调整尤其影响结论。正确−错误 Skill 包含错误文档干扰，必须同时报告正确−格式控制。

## 六、激活干预：探索信号与关键撤回

R155 的 8 道语义原题、32 个位置版本上，Baseline 13/32、Full 16/32、Wrong 17/32、Full−Wrong 13/32，100 随机方向平均约 12.7/32。Full 超过该随机零分布是条件性探索信号；若方向与幅度已固定，经验 p=1/101，但重复使用历史任务和探索选择阻止确证性解读。Wrong 更强，差分无收益，Skill 特异性没有成立。

R157 跨 Skill 选择性交互约 +1.7 pp，区间 [-4.6,7.9]，9 个场景簇，不支持稳定选择性。R151 等审计指出位置版本不独立，部分早期汇总与语义聚合结论不同；R19 部分源与目标是相同题目，不能包装成严格跨任务迁移。隐藏状态可区分提示、方向可以影响输出，均不等于必要功能电路。

## 七、R158 协议审计：论文叙事的转折

R63/R64 长文档条件的 96 条输入全部截断；选项和答案指令大量丢失，候选评分甚至裁剪到 1 token。Format 和短规则题目完整。此前关于完整 Skill 严重损害能力、长文本干扰机制的解释必须撤回。R60–R62 使用同类代码属于风险，未经逐条审计不能声称每条均已确认错误。

R82/R85 短规则输入完整而长条件有截断；短规则局部收益仍需可靠协议复验。R155/R157 后续核对的 381/398 记录未发现同类输入截断，只排除了这一种混淆，并没有证明机制。

R159 恢复比较有 24 道语义题×4 位置×6 条件×3 模型=1728 条。所谓 Full 实为 450 token 摘录，不是完整 SKILL.md。三个模型 Full 为 88.5%、77.1%、95.8%，Format 为 79.2%、87.5%、94.8%；这是旧题协议诊断与选项文本评分，不能直接当作新任务上的最终生成成功。R160 每模型 48 条生成、仅两道旧题用于模板校准，同样不能估计普遍收益。

## 八、真实生成、工具与项目验收阶段

R162–180 转向真实生成、表达式、工具及项目验收，暴露提交协议与执行路径失败。R183 的 18 项目×5 模型×5 条件=450 条是 tokenizer 检查，零生成，最长约 2796 token；它证明预检，不证明行为。

R205/R233 五模型×22 任务×10 条件=1100 条完成记录。按 None、Format、Debug、Verify、Property、MCP、四结构控制顺序，SmolLM2 为 0,0,0,0,1,1,0,0,0,0；Qwen2.5 为 1,2,2,2,2,3,1,2,2,1；Qwen3 为 1,1,0,1,1,1,1,1,1,1；Qwen3.5 为 2,4,2,3,1,2,2,2,2,2；OLMo 全零。OLMo 216 条提交拒绝，4 条进入执行。

Qwen3.5 Verification 的某个交互残差区间虽为正，但相对 Format 的实际成功数减少 1/22；交互残差不能替代绝对能力提升。这类未经多重比较校正、受单题影响的事后区间应标注探索性。R234/R241 小规模提示修复没有消除整体低成功率。

## 九、验收覆盖、数据扩展与尚未完成的建设

R245–250 开始检查公共测试合同和覆盖。参考答案通过、构造错误实现被拒绝，是测试自检，不是独立基准认证。R254 的事后排序反例说明已有公共验收仍可能漏掉真实错误；必须保留冻结原评分并另记补充审计，不能挑选性改分。

R260 有 90 个作者构造任务、270 次参考与负例执行、4500 条预检，但当前 R251 GPU 数据仍为旧的 78 题。R261 的 360 个关系标签尚待独立复核。50 个候选场景族来自旧 78 题，新增 12 题并未因此自动获得独立族认证。独立校准 0/64、最终测试 0/256，开发目标 96 尚未达成。R262 的五模型 3900 条预检是零生成；R265 的词面相似度和近邻分析不能证明语义独立；R266 的失败路径分诊是诊断，不是新一轮 GPU 结果。

## 十、当前 R251 最终结果

'''+new.split('## 实际完成量',1)[1]+'''

## 十一、可保留、需降级与应撤回的结论

| 命题 | 目前证据等级 | 解释 |
|---|---|---|
| Skill 提示会改变内部状态与输出 | 可观察现象 | 不等于任务能力提升 |
| 不同模型响应不同 | 候选行为现象 | 需完整协议、相关任务和独立复验 |
| 完整 Skill 必然严重损害能力 | 撤回 | 核心长文档证据混入输入与评分截断 |
| project-tracker 普遍有效 | 小样本候选 | 不能外推外部场景 |
| 非随机方向可调控行为 | 探索线索 | Wrong 不弱于 Full，未证特异性 |
| Skill 专属功能电路 | 尚未证明 | 稳定差异不是因果选择性 |
| 低秩 Skill 能力空间 | 尚未证明 | 现有小矩阵受秩上界制约 |
| 固定方向可靠增强权重 | 当前不支持 | 不排除其他方法，但无现成正证据 |
| 当前 R251 存在可靠收益 | 不支持 | 区间含零、验收低、协议瓶颈 |

## 十二、下一步的顺序与停止条件

第一步应修复实验载体：在单独校准集验证官方模板、输出抽取、目标文件边界和执行协议，逐类统计提交拒绝、语法失败、执行失败与语义失败。不应在正式测试题上不停改提示直到得到正结果。

第二步应建立可信任务与验收：独立人员审核任务–Skill 相关性、场景族、参考实现及公共测试漏洞；冻结开发、校准、最终测试划分。新增语义任务比复制选项排列更有信息量。

第三步才是冻结后的行为复验：保留 None、Format、真实规则、Wrong、结构控制，报告绝对成功、配对修复/退化、按语义簇区间、输出与上下文预算。结构匹配不等于 token 匹配，应分别报告。

只有在独立测试观察到可靠任务收益和跨条件选择性后，才值得做内部预测与因果干预。届时必须与输出置信度、输入长度及格式合规等廉价基线比较。若这些基线已解释收益，就不必先引入更复杂的隐藏方向理论。

现阶段更合适的论文定位是可靠评估与适配性问题，而非声称发现统一 Skill 向量。若独立完整协议下收益消失，应报告边界与负结果；若收益稳定，再研究可预测性与机制。

## 十三、交付范围与复核方法

原文合订本包含工作区全部 Markdown（排除环境缓存与本次交付目录），历史旧合订本也保留，因而存在有意重复。报告目录和支持文档在清单中分开标识；分类用于导航，不是科学结果认证。轮次跳号表示未找到同名独立文件，不能推断实验没做或已完成。

证据包包含工作区文本报告、Python/PowerShell 脚本、JSON/JSONL/CSV/文本与 YAML 等轻量证据，保留相对路径。排除模型权重、PT 隐藏张量、缓存、环境和既有 ZIP。没有把隐藏张量全部上传，因此它是全量文本证据包，不是完整模型环境镜像。

当前两模型的原始输出、审计、重放、分析共八个文件已重新计算 SHA256，与跨模型分析绑定完全一致；分析脚本哈希也一致。旧轮次只汇编已保存证据，未在本次重新执行每一轮 GPU 或逐条重放所有历史分数。
'''
(D/'EigenSkill_全量实验总汇报_2026-11-09.md').write_text(summary,encoding='utf-8')

with (D/'逐轮报告导航.md').open('w',encoding='utf-8') as f:
    f.write('# 逐轮与文档导航\n\n共收录 %d 份 Markdown，其中报告或状态目录文档 %d 份。轮次标签不等于独立实验次数。\n\n'%(len(docs),len(reports)))
    for e in index:
        f.write(f'- **{e["title"]}** — `{e["path"]}`；{e["scope"]}；{e["bytes"]} 字节\n')
    f.write('\n## 轮次文件覆盖\n\n')
    for n in range(1,267):
        matches=[e['path'] for e in index if str(n) in e['rounds'].split(',')]
        f.write(f'- R{n}: '+('；'.join(matches) if matches else '未找到按此轮次命名的独立 Markdown；请查早期总报告或原始数据，不据此推断是否运行。')+'\n')
(D/'当前批次哈希复核.json').write_text(json.dumps(verified,ensure_ascii=False,indent=2),encoding='utf-8')

exts={'.md','.py','.ps1','.json','.jsonl','.csv','.txt','.yaml','.yml','.toml','.sh'}
evidence=sorted(p for p in W.rglob('*') if p.is_file() and p.suffix.lower() in exts and 'deliverables' not in p.relative_to(W).parts and not any(x in p.parts for x in ['.git','node_modules','.venv','__pycache__']))
manifest=[{'path':str(p.relative_to(W)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in evidence]
(D/'证据文件清单_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(D/'阅读说明.md').write_text('''# 阅读顺序

1. 先读《EigenSkill_全量实验总汇报_2026-11-09.md》，了解哪些结论已撤回或降级。
2. 按《逐轮报告导航.md》定位历史报告。
3. 《全部本地报告与文档_原文合订本.md》保留所有原文，旧内容不能覆盖新审计。
4. 两个 SHA256 清单分别覆盖文档与文本证据；当前批次哈希复核单独列出。

“全量文本证据包.zip”包含报告、原始文本输出、统计、任务与脚本；不含模型权重、PT 隐藏张量、环境与旧 ZIP。任务原文及本地路径属于研究材料，请在公开分享前自行审阅。当前项目非已验证论文结论；本文明确保留探索性与审计边界。
''',encoding='utf-8')
for name, files in [('全部报告交付包.zip',docs),('全量文本证据包.zip',evidence)]:
    with zipfile.ZipFile(D/name,'w',zipfile.ZIP_DEFLATED,compresslevel=6,strict_timestamps=False) as z:
        for p in files:z.write(p,'workspace/'+p.relative_to(W).as_posix())
        for p in sorted(D.iterdir()):
            if p.is_file() and p.suffix!='.zip':z.write(p,'delivery/'+p.name)
    with zipfile.ZipFile(D/name) as z:assert z.testzip() is None
result={'markdown_documents':len(docs),'report_or_status_documents':len(reports),'text_evidence_files':len(evidence),'verified_current_files':len(verified),'archives':[{ 'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p)} for p in D.glob('*.zip')]}
(D/'交付验证.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
