import json,re
from pathlib import Path
from round163_open_tasks import TASKS,grade
root=Path(__file__).resolve().parents[1]
tasks={t['id']:t for t in TASKS}
summary={}
for name in ['qwen25','qwen35']:
 path=root/f'outputs/round163_{name}_open.jsonl'
 assert path.with_suffix('.meta.json').exists()
 rows=[json.loads(l) for l in path.read_text().splitlines()]
 assert len(rows)==16
 revised=[]
 for r in rows:
  assert r['prompt_tokens']+r['max_new_tokens']<=r['context_budget']
  assert tasks[r['task_id']]['prompt'] in r['prompt']
  strict=grade(tasks[r['task_id']],r['output'])
  text=r['output'].strip()
  match=re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',text,re.S)
  diagnostic=grade(tasks[r['task_id']],match.group(1) if match else text)
  revised.append(dict(task_id=r['task_id'],condition=r['condition'],strict=strict,posthoc_unfenced=diagnostic))
 summary[name]={c:dict(n=8,strict=sum(x['strict']['success'] for x in revised if x['condition']==c),posthoc_unfenced=sum(x['posthoc_unfenced']['success'] for x in revised if x['condition']==c)) for c in ['none','correct_document']}
 summary[name]['exhausted']=sum(r['exhausted'] for r in rows)
 summary[name]['rows']=revised
(root/'outputs/round163_regraded.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
lines=['# R163 开放式开发探针：完整输入与客观 JSON 契约','', '日期：2026-11-09。两个真实预训练模型，BF16，无量化、无训练、无权重或激活编辑。8个研究者编写的开发场景，四个真实Skill各2题，两条件，共32条生成。不是独立确认性实验，也不是外部基准或完整代理执行。','','| 模型 | 无Skill严格成功 | 完整Skill严格成功 | 去围栏后无Skill | 去围栏后完整Skill |','|---|---:|---:|---:|---:|']
for name,d in summary.items():
 a,b=d['none'],d['correct_document']
 lines.append(f"| {name} | {a['strict']}/8 | {b['strict']}/8 | {a['posthoc_unfenced']}/8 | {b['posthoc_unfenced']}/8 |")
lines += ['', '严格JSON是主指标。去围栏是观察输出后增加的诊断，不取代预设评分，不能据此宣称确认性收益。', '', '## 协议与评分审计', '', '所有32条检查提示长度+256不超过上下文预算，任务正文完整；输出和token IDs均保存。生成耗尽数：'+str({k:v['exhausted'] for k,v in summary.items()})+'。', '评分器26项正反例检查通过，包含布尔/整数混淆。WSL jsonschema 3.2.0缺少Draft202012Validator，已升级4.26.0；首模型原始评分保留，修复后统一重评保存round163_regraded.json。依赖失败不算模型能力错误。', '', '## 可支持的结论与限制', '', '开放式输出暴露了格式服从、规则执行和Skill内容效应的混合。不能从8题推断总体适配性；目前缺Format、Alternative及长度/结构联合控制。调试题只是诊断/表达式提交，Schema题是部分接口契约，非端到端工具系统。表达式按窄契约匹配，不评价所有等价程序。未做统计显著性或家族排名。', '', '## 下一步', '', '先扩展多样化开发场景与真实代码/接口执行评分，锁定格式宽容辅助指标；增加Format及Alternative控制，再用场景簇分割校准与最终测试。416场景仍是计划，尚未完成，不能宣称已有该规模数据。暂停激活和权重机制研究。', '', '## 复现与原始材料', '', 'sources/round163_run_open.py；sources/round163_open_tasks.py；sources/test_round163_grader.py；sources/round163_summarize.py。数据data/round163_open_development.json；逐条输出outputs/round163_qwen25_open.jsonl与round163_qwen35_open.jsonl；重评outputs/round163_regraded.json。']
(root/'ROUND163_OPEN_DEVELOPMENT_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({k:{c:v[c] for c in ['none','correct_document','exhausted']} for k,v in summary.items()},indent=2))
