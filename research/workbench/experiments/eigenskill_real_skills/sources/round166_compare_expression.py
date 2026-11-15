"""Cross-model audit of frozen expression development probes, not confirmation."""
import hashlib,json,re
from collections import defaultdict
from pathlib import Path
from transformers import AutoTokenizer
from round165_expression_tasks import TASKS,SKILLS,grade
root=Path(__file__).resolve().parents[1]
FILES={'Qwen2.5-1.5B':'round165_qwen25_expression','OLMo2-1B':'round166_olmo_expression'}
CONDITIONS=['none','format','correct_document']+['alternative_'+s for s in SKILLS[1:]]
def sha(b): return hashlib.sha256(b).hexdigest()
def unfence(s):
 m=re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',s.strip(),re.S)
 return m.group(1) if m else s.strip()
data={}; audit={}
tasks={t['id']:t for t in TASKS}
for model,stem in FILES.items():
 p=root/'outputs'/f'{stem}.jsonl';meta=json.loads(p.with_suffix('.meta.json').read_text())
 rows=[json.loads(s) for s in p.read_text().splitlines()]
 assert len(rows)==48==meta['rows']
 assert meta['tasks_sha256']==sha((root/'data/round165_expression_development.json').read_bytes())
 assert meta['grader_sha256']==sha(Path(__file__).with_name('round165_expression_tasks.py').read_bytes())
 tok=AutoTokenizer.from_pretrained(meta['model'],local_files_only=True)
 assert sha(tok.chat_template.encode())==meta['template_sha256']
 assert sha(Path(__file__).with_name('round163_run_open.py').read_bytes())==meta['runner_sha256']
 seen=set();records={};counts={}
 for row in rows:
  key=(row['task_id'],row['condition']);assert key not in seen;seen.add(key)
  task=tasks[row['task_id']]
  suffix=task['prompt']+'\nReturn only valid JSON, with no Markdown fences or commentary.'
  assert suffix in row['prompt'] and sha(suffix.encode())==row['task_sha256']
  assert len(tok.encode(row['prompt'],add_special_tokens=False))==row['prompt_tokens']
  assert row['prompt_tokens']+row['max_new_tokens']<=row['context_budget']
  assert tok.decode(row['output_ids'],skip_special_tokens=True)==row['output']
  c=row['condition']
  if c=='correct_document': s=task['skill']
  elif c.startswith('alternative_'):s=c.removeprefix('alternative_')
  else:s=None
  if s:
   ref=(root/'data/cross_family_skill_snapshots'/s/'SKILL.md').read_text(encoding='utf-8')
   assert ref in row['prompt'] and sha(ref.encode())==row['reference_sha256']
  else:
   ref='' if c=='none' else 'Respond as a JSON object. Follow the requested field names and value types. Do not include Markdown or additional commentary.'
  assert sha(ref.encode())==row['reference_sha256']
  user=('Reference guidance:\n'+ref+'\n\n' if ref else '')+suffix
  expected=tok.apply_chat_template([dict(role='user',content=user)],tokenize=False,add_generation_prompt=True,enable_thinking=False)
  assert expected==row['prompt']
  strict=grade(task,row['output']);diag=grade(task,unfence(row['output']))
  assert strict['success']==row['success']
  records[key]=dict(strict=strict['success'],unfenced=diag['success'],parseable=strict['parseable'],exhausted=row['exhausted'])
 assert seen=={(t,c) for t in tasks for c in CONDITIONS}
 for c in CONDITIONS:
  counts[c]={metric:sum(records[(t,c)][metric] for t in tasks) for metric in ['strict','unfenced','parseable','exhausted']}
 transitions={}
 for c in CONDITIONS[1:]:
  transitions[c]={}
  for metric in ['strict','unfenced']:
   gains=[t for t in tasks if records[(t,c)][metric] and not records[(t,'none')][metric]]
   losses=[t for t in tasks if not records[(t,c)][metric] and records[(t,'none')][metric]]
   transitions[c][metric]=dict(repaired=gains,regressed=losses,net_count=len(gains)-len(losses))
 data[model]=dict(counts=counts,transitions=transitions,per_task={t:{c:records[(t,c)] for c in CONDITIONS} for t in tasks})
 audit[model]=dict(raw_sha256=sha(p.read_bytes()),prompt_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)],generated_tokens=sum(len(r['output_ids']) for r in rows),generation_seconds=sum(r['seconds'] for r in rows),all_eos=all(r['ended_with_eos'] for r in rows),exhausted=sum(r['exhausted'] for r in rows),metadata=meta)
result=dict(sample_role='same 8 development scenarios across models; not independent replication',models=data,audit=audit)
(root/'outputs/round166_cross_model_audit.json').write_text(json.dumps(result,indent=2))
lines=['# R166 跨模型表达式修复与输出契约审计','','日期：2026-11-09。新增OLMo-2-0425-1B-Instruct真实BF16 GPU运行48条，与R165 Qwen2.5-1.5B的48条逐题比较。8个相同开发场景，6条件；不是16个独立任务，不是新测试集复现。使用各自官方聊天模板、greedy、256-token预算；没有训练、量化或内部干预。','','## 成功率分解','','每格为严格JSON且行为通过 / 去围栏后行为通过（分母8）。去围栏为诊断，不改变主指标。','','| 条件 | Qwen2.5-1.5B | OLMo2-1B |','|---|---:|---:|']
for c in CONDITIONS:
 vals=[data[m]['counts'][c] for m in FILES]
 lines.append('| '+c+' | '+' | '.join(f"{v['strict']}/8 / {v['unfenced']}/8" for v in vals)+' |')
lines+=['','## 格式与预算分解','','| 模型 | 条件 | JSON可解析 | 严格行为通过 | 预算耗尽 |','|---|---|---:|---:|---:|']
for m in FILES:
 for c in CONDITIONS:
  v=data[m]['counts'][c]
  lines.append(f"| {m} | {c} | {v['parseable']}/8 | {v['strict']}/8 | {v['exhausted']}/8 |")
lines+=['','## 配对变化','','与各自None比较；修复和退化按同一道语义题配对统计，不能根据两个总正确数推断逐题转换。','','| 模型 | 条件 | 严格：修复/退化 | 去围栏：修复/退化 |','|---|---|---:|---:|']
for m in FILES:
 for c in CONDITIONS[1:]:
  v=data[m]['transitions'][c]
  lines.append(f"| {m} | {c} | {len(v['strict']['repaired'])}/{len(v['strict']['regressed'])} | {len(v['unfenced']['repaired'])}/{len(v['unfenced']['regressed'])} |")
lines+=['','## 协议与解释限制','']
for m,v in audit.items(): lines.append(f"- {m}：48条唯一记录，提示token范围{v['prompt_range']}；全部EOS={v['all_eos']}；预算耗尽{v['exhausted']}条；任务哈希、完整文档、token重新计数、解码与评分回放通过。")
lines+=['','去围栏诊断仅删除包裹整个输出的单一Markdown围栏；含附加解释、额外字段或无效JSON转义的输出仍失败。因此诊断成功率也不是模型潜在修复能力的完整测量，不应将剩余失败全部归为推理错误。',
'评分器和固定测试沿用R165，未根据OLMo结果调整。AST解释器允许等价算术表达式，禁止任意Python程序。所有测试只验证有限输入，不能证明程序完全正确。','完整systematic-debugging强调先调查根因再修复；本轮只提交局部表达式，未提供工具与完整调查轨迹，不能测量整个流程Skill的执行效用。',
'仅8个手写开发场景，且全为微型调试表达式；没有完成四领域96开发场景、适用性独立标注或结构长度联合控制。Alternative不等于Wrong；不能据此归因家族、架构或Skill专属机制。','本报告提供配对转换，不把小样本探索当成显著性发现。不选择表现最优文档宣称方法有效。当前仍处H1/H2测量开发，H3/H4方法与H5机制未获验证。','','## 可复现文件','','原始新增：outputs/round166_olmo_expression.jsonl及.meta.json；完整审计和逐题配对：outputs/round166_cross_model_audit.json；冻结任务：data/round165_expression_development.json。','运行（实验根目录）：`python3 sources/round163_run_open.py --model /home/rui/models/OLMo-2-0425-1B-Instruct --task-module round165_expression_tasks --cross-controls --out outputs/round166_olmo_expression.jsonl`。已有输出拒绝覆盖。','分析：`python3 sources/round166_compare_expression.py`。','','## 后续研究门槛','','先以明确代理权限和输入证据的任务扩充四领域开发集，运行前审查适用性与验收条件；评分器覆盖格式合规、语义行为和预算三部分。冻结开发协议后再扩充正式模型矩阵；最终测试与校准集继续隔离，不使用这些8题选择方法后声称独立复现。']
(root/'ROUND166_CROSS_MODEL_EXECUTABLE_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({m:v['counts'] for m,v in data.items()},indent=2))
