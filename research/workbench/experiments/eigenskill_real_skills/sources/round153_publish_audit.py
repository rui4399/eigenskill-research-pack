from pathlib import Path
import json,zipfile
ROOT=Path(__file__).resolve().parents[1]
notice='> 2026-11-08 审计更正：96/48/24条位置版本分别不代表96/48/24道独立原题。第20轮目标只有12道语义原题；按语义合并全部位置与标签排列后，各条件均为12/12。第19轮24个源目标组合中18个属于同一道原题，不足以支持纯跨任务迁移失败结论。详见 ROUND151_PROTOCOL_AUDIT_2026-11-08.md。历史表格保留供追溯，解释以审计为准。\n\n'
names=['EIGENSKILL_ALL_ROUNDS_MASTER_SUMMARY_2026-11-08.md','ROUND141_THREE_MODEL_LAYER23_ACTIVATION_COMPARISON_2026-11-08.md','ROUND144_CROSS_TASK_ACTIVATION_PILOT_2026-11-08.md','ROUND147_AVERAGED_SKILL_TRANSFER_2026-11-08.md']
for name in names:
    p=ROOT/name
    text=p.read_text(encoding='utf-8')
    backup=p.with_suffix('.md.pre-round151.bak')
    if not backup.exists(): backup.write_text(text,encoding='utf-8')
    if notice not in text: text=notice+text
    text=text.replace('Qwen2.5 为 −3.1/−3.1 pp。Qwen2.5 的随机方向也为负','Qwen2.5 为 +1.0/−7.3 pp。Qwen2.5 的随机方向为 0 pp')
    p.write_text(text,encoding='utf-8')
p=ROOT/'sources/make_round141_report.py'
text=p.read_text(encoding='utf-8').replace('Qwen2.5 为 −3.1/−3.1 pp。Qwen2.5 的随机方向也为负','Qwen2.5 为 +1.0/−7.3 pp。Qwen2.5 的随机方向为 0 pp')
p.write_text(text,encoding='utf-8')
check=json.loads((ROOT/'outputs/round152_live_hook_check.json').read_text())
p=ROOT/'ROUND151_PROTOCOL_AUDIT_2026-11-08.md'
text=p.read_text(encoding='utf-8')
text+='\n## 真实模型回写核验\n\nQwen3.5-0.8B本地BF16已实际加载并推理。第23个block（零基索引22）的hook输出与hidden_states[23]最大绝对差为0；原样回写后末端logits最大绝对差为0。这次检查未发现该模型该层的归一化错位。A/B/C/D带前导空格均为单token。该核验只覆盖一个短提示，不代表长提示截断或其他模型已全部验证。完整数值见outputs/round152_live_hook_check.json。\n'
p.write_text(text,encoding='utf-8')
archive=ROOT/'EIGENSKILL_REPORTS_WITH_AUDIT_2026-11-08.zip'
reports=sorted(ROOT.glob('*.md'))
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for report in reports: z.write(report,report.name)
    for name in ['round151_protocol_audit.json','round152_live_hook_check.json','round155_matched_null_analysis.json','round157_cross_skill_analysis.json']:
        z.write(ROOT/'outputs'/name,'outputs/'+name)
    for name in ['round154_matched_null.meta.json','round156_cross_skill_pilot.meta.json']:
        z.write(ROOT/'outputs'/name,'outputs/'+name)
    for name in ['round151_protocol_audit.py','round152_live_hook_check.py','round154_matched_null.py','round155_analyze_matched_null.py','round156_cross_skill_pilot.py','round157_analyze_cross_skill.py']:
        z.write(ROOT/'sources'/name,'sources/'+name)
with zipfile.ZipFile(archive) as z: assert z.testzip() is None
print(json.dumps({'report_count':len(reports),'archive':str(archive),'live_check':check},ensure_ascii=False,indent=2))
