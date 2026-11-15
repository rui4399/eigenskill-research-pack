"""Frozen-output parser comparison and exploratory paired task bootstrap."""
import json,hashlib,random
from pathlib import Path
from collections import Counter
from round268_protocol_calibration import ROOT,extract,grade,tasks
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    rng=random.Random(268)
    lookup={t['task']:t for t in tasks()}
    summary={}; replay=[]
    lines=['# R268：兼容源码与单围栏的提交接口校准','',
    '本轮为16道作者新编校准候选题，四领域各4题；未经过独立语义审核，不声称外部基准或与历史语义家族严格独立。两模型均使用本地真实预训练权重BF16，无训练、量化、权重修改、激活干预或Skill加载。',
    '', '## 直接生成结果','',
    '|模型|提交指令|格式/静态检查有效|进入执行|成功导入|功能验收通过|生成预算耗尽|',
    '|---|---|---:|---:|---:|---:|---:|']
    for model in ['Qwen3.5-0.8B','OLMo-2-0425-1B-Instruct']:
        path=ROOT/f'outputs/round268_{model}_protocol_calibration.jsonl'
        rows=[json.loads(x) for x in path.read_text().splitlines()]
        assert len(rows)==32 and len({(r['task'],r['interface']) for r in rows})==32
        assert all(r['prompt_tokens']+768<=r['context_budget'] for r in rows)
        metrics={}
        keys=['format_valid','execution_entered','execution_success','hidden_pass','budget_reached']
        for interface in ['strict','canonical']:
            group=[r for r in rows if r['interface']==interface]
            metrics[interface]={k:sum(r[k] for r in group) for k in keys}
            lines.append('|'+model+'|'+interface+'|'+'|'.join(f'{metrics[interface][k]}/16' for k in keys)+'|')
        by={(r['task'],r['interface']):r for r in rows}
        ids=sorted(lookup)
        differences=[int(by[t,'canonical']['hidden_pass'])-int(by[t,'strict']['hidden_pass']) for t in ids]
        boots=sorted(sum(rng.choice(differences) for _ in ids)/16 for _ in range(10000))
        transitions=Counter(f'{int(by[t,"strict"]["hidden_pass"])}->{int(by[t,"canonical"]["hidden_pass"])}' for t in ids)
        parser_counts=Counter()
        # Replay the same output only under the OTHER parser. Original score is immutable.
        for r in rows:
            other='canonical' if r['interface']=='strict' else 'strict'
            result=grade(lookup[r['task']],r['raw_output'],other)
            parser_counts[f'{r["interface"]}_outputs:{other}_format']+=result['format_valid']
            parser_counts[f'{r["interface"]}_outputs:{other}_hidden']+=result['hidden_pass']
            replay.append(dict(model=model,task=r['task'],generation_interface=r['interface'],evaluation_interface=other,**result))
        summary[model]=dict(records=32,raw_sha256=digest(path),metrics=metrics,paired_transitions=dict(transitions),canonical_minus_strict=sum(differences)/16,exploratory_task_bootstrap_95=[boots[249],boots[9749]],cross_parser_counts=dict(parser_counts),prompt_tokens_range=[min(r['prompt_tokens'] for r in rows),max(r['prompt_tokens'] for r in rows)])
    lines+=['','## 配对差异与同输出提取器比较','',
    '区间为固定随机种子的逐题配对百分位Bootstrap，10000次，仅作探索性描述；任务家族未经独立审核，不能把它当作已审核家族簇置信区间。样本16题，未作确证性显著性声明。',
    '', '```json',json.dumps(summary,ensure_ascii=False,indent=2),'```','',
    '同输出比较：每条原始输出仅更换提取器再评分，记录另存，不覆盖直接生成成绩。这能测量固定输出上的提取器差异；不同提交指令下重新生成的差异还包含模型生成行为的变化。',
    '', '## 解释与限制','',
    'Canonical v3接受原始Python源码，或恰好一个完整Python围栏，允许围栏外说明；拒绝多块、不完整块和静态政策违规，不修复代码。实现把包含三反引号的文本交给围栏分支；源代码字符串本身含三反引号属于尚未覆盖的边界，不能声称已证明对任意合法Python源码构成Strict的严格超集。',
    '', '所有比例以全部16题为分母。execution_success仅表示模块成功导入；hidden_pass要求隔离执行退出码为0且全部断言通过。隐藏测试不呈现给模型，但对研究者公开，覆盖有限，不代表完整功能证明。',
    '', '本轮仍不测量Skill效用，不据此选择有收益的Skill。若接口可测量性改善但功能仍处地板，应先在另批开发题校准任务难度和题意，再冻结新验证批次；现有90题始终保留开发集身份。两名独立盲法审核者的语义审核仍需真实人员完成。',
    '', '## 文件与运行','',
    '`sources/round268_protocol_calibration.py`：冻结运行器；`sources/round268_tasks.py`：16题；`data/round268_protocol_calibration_v3.json`：实际清单。',
    '', '```bash','python3 sources/round268_protocol_calibration.py',
    'python3 sources/round268_protocol_calibration.py --model Qwen3.5-0.8B --preflight',
    'python3 sources/round268_protocol_calibration.py --model OLMo-2-0425-1B-Instruct --preflight',
    '# 生成命令拒绝覆盖；再次试验应另建版本',
    'python3 sources/round268_protocol_calibration.py --model Qwen3.5-0.8B --run',
    'python3 sources/round268_protocol_calibration.py --model OLMo-2-0425-1B-Instruct --run',
    'python3 sources/analyze_round268.py','```','',
    '使用WSL Ubuntu-22.04系统python3与/home/rui/models本地缓存。R251和R267原始成绩保持冻结。']
    lines += ['', '## 本轮结果判断与下一轮决策', '',
    'Qwen两接口均为16/16格式有效、16/16成功导入、4/16功能通过。逐题为3题共同通过、各1题只在一种指令下通过、11题共同失败；总分相同并不代表逐题行为不变。Canonical−Strict为0 pp，探索性逐题区间为[-18.75,+18.75] pp。', '',
    'OLMo严格接口仅1/16进入执行且0/16功能通过；兼容接口15/16进入执行、14/16导入、1/16功能通过。兼容指令使进入执行增加87.5 pp，但功能仅增加6.25 pp（1题），探索性逐题区间[0,+18.75] pp，不能据此宣称稳定功能提升。', '',
    '固定原始输出再换提取器：OLMo严格指令生成的16份输出，在兼容提取器下16份格式有效、1份功能通过；兼容指令生成的16份输出，在严格提取器下0份格式有效、0份通过。可见提交前拒绝确实遮蔽了至少一份能通过当前测试的代码，但多数可提取代码仍有功能错误。Qwen两组输出互换提取器后均仍为16份有效、4份通过。', '',
    '64条真实生成均未耗尽768新token预算；提示长度Qwen为76–113 token、OLMo为80–119 token，全部满足提示加完整生成预算不超过8192。另有64次gold/mutant隔离自检和64条同输出交叉评分记录；这些均不是额外模型生成。14项提取器边界观察已另存，包含一个已知合法源码含三反引号的拒绝边界。', '',
    '本轮不支持直接进入大规模Skill效用矩阵：OLMo兼容接口功能成功仍只有1/16，Qwen也只有4/16。下一轮先冻结修复上述边界的兼容提取器，另编一批具有明确输入输出示例、分层难度的开发校准题，避免改写本轮成绩。若得到多个场景中的成功与失败，再启动独立语义审核与新的Skill/Format配对验证。R267和R268题目不同，不把跨轮分数变化当作接口版本的因果效果。']
    (ROOT/'outputs/round268_cross_parser_replay.json').write_text(json.dumps(replay,indent=2))
    (ROOT/'outputs/round268_summary.json').write_text(json.dumps(summary,indent=2))
    (ROOT/'ROUND268_COMPATIBLE_INTERFACE_REPORT_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(summary))
if __name__=='__main__':main()
