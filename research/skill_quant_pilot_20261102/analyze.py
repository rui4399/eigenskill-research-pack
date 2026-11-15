import json,hashlib,statistics,re
from pathlib import Path
P=Path(__file__).resolve().parent
V=Path('/mnt/d/Desktop/量化/EigenSkill-Q/obsidian/EigenSkill-Q/Skill-Model-Compatibility')
summary={}
diagnostic={}
tasks={t['id']:t for t in json.loads((P/'tasks.json').read_text())}
for f in sorted(P.glob('results-*.jsonl')):
    rows=[json.loads(s) for s in f.read_text().splitlines()]
    diagnostic[f.stem]=[]
    for r in rows:
        if r['family'] not in ['F1','F2']:continue
        s=r['trace'][0]['output'].strip(); fence=chr(96)*3
        if s.startswith(fence) and s.endswith(fence):
            s=s[len(fence):-len(fence)].strip()
            if s.startswith('json'):s=s[4:].strip()
        try:
            value=json.loads(s);expected=tasks[r['task_id']]['expected']
            correct=isinstance(value,dict) and value==expected and all(type(value[k]) is type(v) for k,v in expected.items())
        except Exception:correct=False
        diagnostic[f.stem].append(dict(task_id=r['task_id'],condition=r['condition'],strict_success=r['strict_success'],content_correct_after_fence_removal=correct))
    assert len(rows)==32 and len({(r['task_id'],r['condition']) for r in rows})==32
    groups={}
    for c in ['none','short','full','irrelevant']:
        rr=[r for r in rows if r['condition']==c]
        groups[c]=dict(success=sum(r['strict_success'] for r in rr),n=len(rr))
    summary[f.stem]=dict(groups=groups,success=sum(r['strict_success'] for r in rows),seconds=sum(r['seconds'] for r in rows),peak_gib=max(r['peak_vram_bytes'] for r in rows)/1024**3,errors={k:sum(r['error_type']==k for r in rows) for k in sorted({r['error_type'] for r in rows if r['error_type']})})
(P/'summary.json').write_text(json.dumps(summary,indent=2))
(P/'format-diagnostic.json').write_text(json.dumps(diagnostic,indent=2))
b=json.loads((P/'manifest-bf16-v2.json').read_text());q=json.loads((P/'manifest-int4-v2.json').read_text())
assert b['generation_config']==q['generation_config']
lines=['# 本地试跑报告：E0验收与协议诊断','','日期：2026-11-02。共完成128次episode：两个协议版本，各含BF16和旧GPTQ各32次。每配置为8个开发任务×4提示条件，单种子17。未启动320次试点或确认实验。','','## 修正后的v2结果','','|条件|BF16严格成功|旧GPTQ严格成功|','|---|---:|---:|']
for c in ['none','short','full','irrelevant']:
    x=summary['results-bf16-v2']['groups'][c];y=summary['results-int4-v2']['groups'][c]
    lines.append(f"|{c}|{x['success']}/8|{y['success']}/8|")
for key in ['results-bf16-v2','results-int4-v2']:
    x=summary[key];lines.append(f"{key}：总成功{x['success']}/32；episode耗时合计{x['seconds']:.1f}秒；峰值PyTorch已分配显存{x['peak_gib']:.2f}GiB。")
lines+=['','## 观察与验收决定','','v1频繁因Markdown代码围栏而非裸JSON失败。v2统一增加裸JSON要求，并覆盖完整GenerationConfig；已验证两精度配置完全一致。v1解码配置不同，不用于精度比较。','','BF16 v2的F3-0无技能正确读取记录并提交13，完整技能却在读完后再次调用list_records，把args写成字符串。F4-0完整技能收到瞬时错误后将cursor改为retry；无技能使用start_cursor。两者都不符合接口。F2还存在单位换算错误。原始输出与工具返回完整保存，不能把所有失败归为格式。','','加载、注入、模拟工具与日志已跑通，但恢复任务仍在地板，任务与评分验收门槛未通过。因此按设计停止扩量，本轮不能支持或否定量化改变技能收益的假设。','','## 实际条件与限制','','本机WSL Python3.10、PyTorch2.12.0+cu130、Transformers5.8.1，RTX5070 Laptop 8GB。BF16为本地Qwen2.5-1.5B-Instruct。旧GPTQ采用4bit/group128/symmetric/desc_act=false，实际加载TorchLinear；量化内核和attention实现未完全统一。旧产物的校准来源、底模revision尚未核实，不能据此估计纯量化因果效应。','','仅每族两个手工开发实例，同任务跨版本复用，不能当128个独立样本。full约357–378tokens，含重复通用检查语句，未达到原设计400–700tokens；无关对照仍共享部分工具概念。这是框架冒烟材料，不能用于正式机制结论。工具观察通过user-role消息传递，尚非原生function calling。','','v2提交评分要求已读取必需来源，防止猜中数字被误判成功。耗时未含加载与预热，显存为PyTorch allocator统计而非整卡占用，不能宣称量化加速。','','## 下一轮具体修正','','先补清楚cursor枚举与错误契约，将恢复拆为瞬时重试、分页、去重三个开发难度层；制作非重复技能和更独立的等长无关对照，并补评分器正反测试。另存v3协议后重新验收。正式量化对照需同源revision和独立校准清单；达到非地板门槛后再扩至每族10项。','','## 保存产物','','实验目录：D:/Desktop/量化/EigenSkill-Q/work/skill_quant_pilot_20261102。run_pilot.py为最终脚本；results-*.jsonl保留128次逐轮轨迹，manifest记录环境与解码，tasks.json和skills.json保存任务正文，summary.json保存统计。旧v1源码未单独快照，不能按当前源码逐字复现旧版本；后续应在执行前保存源文件快照。']
artifact=[]
for folder in ['/home/rui/models/Qwen2.5-1.5B-Instruct','/home/rui/eigenskill_artifacts/qwen25_1p5b_gptq_model_smoke4_2026_06_08']:
    for f in sorted(Path(folder).iterdir()):
        if f.is_file():
            h=hashlib.sha256()
            with f.open('rb') as stream:
                for chunk in iter(lambda:stream.read(8*1024*1024),b''):h.update(chunk)
            artifact.append(dict(path=str(f),bytes=f.stat().st_size,sha256=h.hexdigest()))
(P/'artifact-hashes.json').write_text(json.dumps(artifact,indent=2))
lines+=['','实际模型与配置文件大小和SHA256已保存于artifact-hashes.json。']
report=chr(10).join(lines)+chr(10)
(P/'REPORT.md').write_text(report,encoding='utf-8')
(V/'03-研究路线/本地试跑报告-20261102.md').write_text(report,encoding='utf-8')
entry=V/'开始阅读.md';s=entry.read_text(encoding='utf-8')
if '[[本地试跑报告-20261102]]' not in s:entry.write_text(s+chr(10)+'- [[本地试跑报告-20261102]]：128次开发性验收与失败诊断。'+chr(10),encoding='utf-8')
print(report[:1800])
