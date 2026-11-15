"""Audit cross-Skill development generation without modifying raw predictions."""
import hashlib,json,re
from collections import defaultdict
from pathlib import Path
from round163_open_tasks import TASKS,SKILLS,grade
from transformers import AutoTokenizer
root=Path(__file__).resolve().parents[1]
path=root/'outputs/round164_smol_cross_open.jsonl'
meta=json.loads(path.with_suffix('.meta.json').read_text())
tokenizer=AutoTokenizer.from_pretrained(meta['model'],local_files_only=True)
rows=[json.loads(l) for l in path.read_text().splitlines()]
tasks={t['id']:t for t in TASKS}
assert len(rows)==48==meta['rows']
assert meta['tasks_sha256']==hashlib.sha256((root/'data/round163_open_development.json').read_bytes()).hexdigest()
seen=set(); groups=defaultdict(list)
for r in rows:
 key=(r['task_id'],r['condition']);assert key not in seen;seen.add(key)
 suffix=tasks[r['task_id']]['prompt']+'\nReturn only valid JSON, with no Markdown fences or commentary.'
 assert suffix in r['prompt']
 assert hashlib.sha256(suffix.encode()).hexdigest()==r['task_sha256']
 assert r['prompt_tokens']+r['max_new_tokens']<=r['context_budget']
 assert len(tokenizer.encode(r['prompt'],add_special_tokens=False))==r['prompt_tokens']
 assert tokenizer.decode(r['output_ids'],skip_special_tokens=True)==r['output']
 if r['condition']=='correct_document':
  refskill=r['skill']
 elif r['condition'].startswith('alternative_'):
  refskill=r['condition'].removeprefix('alternative_')
 else:
  refskill=None
 if refskill:
  reference=(root/'data/cross_family_skill_snapshots'/refskill/'SKILL.md').read_text(encoding='utf-8')
  assert reference in r['prompt']
  assert hashlib.sha256(reference.encode()).hexdigest()==r['reference_sha256']
 g=grade(tasks[r['task_id']],r['output']);assert g['success']==r['success']
 text=r['output'].strip();m=re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',text,re.S)
 diag=grade(tasks[r['task_id']],m.group(1) if m else text)
 if r['condition'] in ['none','format']:direction=r['condition']
 elif r['condition']=='correct_document':direction=r['skill']
 else:direction=r['condition'].removeprefix('alternative_')
 groups[direction].append(dict(task_id=r['task_id'],task_skill=r['skill'],strict=g['success'],unfenced=diag['success'],exhausted=r['exhausted']))
assert all(len(v)==8 for v in groups.values())
result=dict(model=meta['model'],raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),groups=groups,exhausted=sum(r['exhausted'] for r in rows),all_eos=all(r['ended_with_eos'] for r in rows),prompt_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)])
(root/'outputs/round164_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
lines=['# R164 跨 Skill 开放任务开发矩阵','', '日期：2026-11-09。SmolLM2-1.7B-Instruct，BF16、greedy，未量化，未训练，无权重和激活修改。8道R163开发原题，每题运行None、Format和四份完整真实Skill文档，共48条。不是新的独立测试集。','','| 条件/文档 | 严格JSON契约成功 | 去围栏诊断成功 |','|---|---:|---:|']
for k in ['none','format']+SKILLS:
 v=groups[k];lines.append(f"| {k} | {sum(x['strict'] for x in v)}/8 | {sum(x['unfenced'] for x in v)}/8 |")
lines+=['','## Skill文档 × 任务领域（严格成功，每格2题）','','| 文档 | Debugging | Verification | Property | MCP |','|---|---:|---:|---:|---:|']
for k in SKILLS:
 lines.append('| '+k+' | '+' | '.join(str(sum(x['strict'] for x in groups[k] if x['task_skill']==s))+'/2' for s in SKILLS)+' |')
lines+=['','## 审计与解释边界','',f"48条唯一任务条件记录、完整任务后缀和SHA256、上下文预算、重新评分与原始成功字段一致性均通过。提示token范围{result['prompt_range']}。生成预算耗尽{result['exhausted']}条；全部EOS结束：{result['all_eos']}。",'依赖校验在GPU加载前完成；本次记录随机种子163及runner/grader哈希。没有依照结果改变任务、Skill或严格评分。去围栏仍只作诊断。','每个领域仅2题，不能检验稳定交互。其他Skill只是Alternative条件，未独立标注Irrelevant或Conflicting，不能把非目标Skill直接视为错误策略。Format与真实文档没有长度匹配，尚不能分离长度/结构/语义机制。','Verification旧测试题可能内容判断正确却违反字段枚举；严格契约失败不等于推理全错。当前完成题中的提供证据与亲自执行验证存在情景适用性问题，需在后续任务中明确代理权限与证据来源，保留本轮结果不事后改题。','','## 下一步','', '完善能执行的代码修复和接口契约任务，独立审查场景和适用性标签，再扩大到96个开发场景与5模型；最终256场景继续封存规划，不使用开发题冒充最终测试。H1/H2仍未达到稳定效用证据门槛，H3/H4暂不进入方法效果宣称。','','## 复现','', '运行：python3 sources/round163_run_open.py --model /home/rui/models/SmolLM2-1.7B-Instruct --cross-controls --out outputs/round164_smol_cross_open.jsonl（路径以实验目录为工作目录；已存在输出会拒绝覆盖）。','分析：python3 sources/round164_analyze.py。原始记录outputs/round164_smol_cross_open.jsonl，元数据同名.meta.json，审计outputs/round164_audit.json。']
(root/'ROUND164_CROSS_SKILL_OPEN_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({k:dict(strict=sum(x['strict'] for x in v),unfenced=sum(x['unfenced'] for x in v)) for k,v in groups.items()},indent=2))
