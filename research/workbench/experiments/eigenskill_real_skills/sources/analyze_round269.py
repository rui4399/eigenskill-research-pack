"""Descriptive R269 analysis. No score rewriting or significance claims."""
import collections,hashlib,json,re
from pathlib import Path
from round269_protocol_calibration import ROOT,tasks

def main():
    lookup={t['task']:t for t in tasks()}
    result={};diagnostics=[]
    for model in ['Qwen3.5-0.8B','OLMo-2-0425-1B-Instruct']:
        p=ROOT/f'outputs/round269_{model}_protocol_calibration.jsonl'
        rows=[json.loads(x) for x in p.read_text().splitlines()]
        assert len(rows)==48 and len({(r['task'],r['interface']) for r in rows})==48
        assert all(r['prompt_tokens']+768<=r['context_budget'] for r in rows)
        metrics={}
        for interface in ['strict','canonical']:
            group=[r for r in rows if r['interface']==interface]
            metrics[interface]={k:sum(bool(r[k]) for r in group) for k in ['format_valid','execution_entered','execution_success','hidden_pass','budget_reached']}
            metrics[interface]['by_difficulty']={d:sum(r['hidden_pass'] for r in group if lookup[r['task']]['difficulty']==d) for d in ['easy','medium','hard']}
        for r in rows:
            if r['hidden_pass']:kind='pass'
            elif not r['format_valid']:kind='format_or_static_policy'
            elif not r['execution_success']:kind='import_or_runtime_before_import'
            elif r['execution'].get('timeout'):kind='timeout'
            else:
                stderr=r['execution'].get('stderr','')
                if 'AssertionError' in stderr:kind='assertion_failure'
                elif re.search(r'(TypeError|AttributeError|NameError|KeyError|IndexError|ValueError)',stderr):kind='runtime_exception'
                else:kind='other_after_import'
            diagnostics.append(dict(model=model,task=r['task'],difficulty=lookup[r['task']]['difficulty'],interface=r['interface'],kind=kind,error=r.get('error'),stderr_excerpt=(r.get('execution') or {}).get('stderr','')[-800:]))
        result[model]=dict(raw_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),metrics=metrics,diagnostic_counts=dict(collections.Counter(x['kind'] for x in diagnostics if x['model']==model)))
    (ROOT/'outputs/round269_summary.json').write_text(json.dumps(result,indent=2))
    (ROOT/'outputs/round269_failure_diagnostics.json').write_text(json.dumps(diagnostics,indent=2))
    lines=['# R269：功能可测量性与预设难度校准','',
    '24道作者开发题，四领域各6题；每领域简单、中等、困难各2题。难度由题意及参考实现的操作复杂度在模型生成前标记，未接受独立人工难度审核；与R267/R268有语义相似题，不是独立泛化测试。未加载Skill。',
    '', '|模型|接口|格式有效|进入执行|成功导入|隐藏测试通过|简单|中等|困难|', '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for model,v in result.items():
        for interface,m in v['metrics'].items():
            lines.append(f"|{model}|{interface}|{m['format_valid']}/24|{m['execution_entered']}/24|{m['execution_success']}/24|{m['hidden_pass']}/24|{m['by_difficulty']['easy']}/8|{m['by_difficulty']['medium']}/8|{m['by_difficulty']['hard']}/8|")
    lines+=['','## 失败诊断','',
    '分类由原始执行记录自动判定，未改写冻结分数。`format_or_static_policy`同时包含提取失败及静态拒绝；`import_or_runtime_before_import`包含导入前运行异常。其余错误需结合逐条stderr查看，自动类别不是经人工复核的算法原因。',
    '', '```json',json.dumps({k:v['diagnostic_counts'] for k,v in result.items()},indent=2),'```','',
    '## 协议与结论边界','',
    '使用两种本地预训练模型BF16、贪心生成、768新token、完整输入预算断言；无量化、训练或权重编辑。所有比例以24题为分母。Strict与Canonical提示不同，差异包括生成行为变化；本轮不测量Skill效用。gold/mutant各接口隔离自检共96次，解析器18项边界回归，均不是模型生成。',
    '', '24题为开发校准候选，题目难度未经独立审核，隐藏断言覆盖有限。不能凭分数直接宣布正式行为评估已可测量；应先看是否多个任务簇同时出现成功和失败，再冻结后续协议及独立测试。']
    (ROOT/'ROUND269_FUNCTIONAL_CALIBRATION_REPORT_2026-11-09.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(result))
if __name__=='__main__':main()
