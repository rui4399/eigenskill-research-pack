"""Audit cross-Skill development generation without modifying raw predictions."""
import hashlib,json,re
from collections import defaultdict
from pathlib import Path
from round165_expression_tasks import TASKS,SKILLS,grade
from transformers import AutoTokenizer
root=Path(__file__).resolve().parents[1]
path=root/'outputs/round165_qwen25_expression.jsonl'
meta=json.loads(path.with_suffix('.meta.json').read_text())
tokenizer=AutoTokenizer.from_pretrained(meta['model'],local_files_only=True)
rows=[json.loads(l) for l in path.read_text().splitlines()]
tasks={t['id']:t for t in TASKS}
assert len(rows)==48==meta['rows']
assert meta['tasks_sha256']==hashlib.sha256((root/'data/round165_expression_development.json').read_bytes()).hexdigest()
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
(root/'outputs/round165_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))

lines=['# R165 固定测试的表达式修复开发实验','','Qwen2.5-1.5B-Instruct，真实预训练模型，BF16，greedy；未训练、未量化、无权重或激活编辑。8个新编开发场景，每场景6条件，共48次生成。所有任务属于小型调试表达式修复，不代表完整代理任务，也不是外部独立基准。','','## 主要结果','','| 条件 | 严格JSON且行为通过 | 去围栏诊断 |','|---|---:|---:|']
for k in ['none','format']+SKILLS:
 v=groups[k];lines.append(f"| {k} | {sum(x['strict'] for x in v)}/8 | {sum(x['unfenced'] for x in v)}/8 |")
lines+=['','## 逐题严格成功矩阵','','| 场景 | None | Format | Debug | Verify | Property | MCP |','|---|---:|---:|---:|---:|---:|---:|']
for t in TASKS:
 lines.append('| '+t['id']+' | '+' | '.join(str(int(next(x['strict'] for x in groups[k] if x['task_id']==t['id']))) for k in ['none','format']+SKILLS)+' |')
lines+=['','## 预先固定的验收与协议审计','','8个场景：分页上界、区间裁剪、折扣比例、温度换算、中点、过期边界、向上整除、闭区间判断。每题3至5个固定输入，生成前已冻结预期输出。评分执行受限AST解释器，没有执行模型提供的任意Python程序。只支持数值、现有变量、有限算术、比较、条件表达式和min/max。不同表达式可通过相同行为测试；通过有限测试不等于形式正确性证明。','评分器在推理前通过40项检查：参考修复、等价修复、原错误、禁止调用和错误类型。原错误必须至少违反一个固定测试。严格JSON为主指标；去围栏诊断不替代主指标。',f"原始48条唯一记录已重计token、重解码输出、验证完整Skill和任务后缀哈希、重放评分。提示token范围：{result['prompt_range']}；256-token预算耗尽：{result['exhausted']}；全部EOS：{result['all_eos']}。",'','## 解释边界与下一步','','这轮是评分器开发，不是R159历史任务的独立复现。只有8个研究者编写的简单调试场景，不能推断总体收益、稳定交互或内部机制。没有按结果修改测试；非目标文档只称Alternative，尚未独立审定其相关性。长度和结构联合匹配仍缺。应先扩充并独立审查场景、适用性和难度，再进行多模型比较；不得以本轮小样本开启权重编辑。','','## 文件与复现','','任务/评分：sources/round165_expression_tasks.py；冻结任务：data/round165_expression_development.json；原始记录：outputs/round165_qwen25_expression.jsonl；审计：outputs/round165_audit.json。','实验根目录运行：`python3 sources/round163_run_open.py --model /home/rui/models/Qwen2.5-1.5B-Instruct --task-module round165_expression_tasks --cross-controls --out outputs/round165_qwen25_expression.jsonl`。已存在输出拒绝覆盖。','审计生成报告：`python3 sources/round165_analyze.py`。']
lines += ['', '## 本轮具体判断', '', 'MCP文档严格成功4/8，高于None的2/8，但去围栏后两者均为4/8。Debugging与Verification严格成功均0/8，去围栏后也均4/8。条件差异涉及输出契约遵循，不能据此宣称MCP提高调试能力或Debugging破坏修复推理。仅8题，不作确证性显著性结论。']
(root/'ROUND165_EXECUTABLE_REPAIR_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({k:dict(strict=sum(x['strict'] for x in v),unfenced=sum(x['unfenced'] for x in v)) for k,v in groups.items()},indent=2))
