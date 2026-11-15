"""Four authored development contracts; no inference or frozen-input edits."""
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-weighted-batch-mean': dict(domain='debugging',cluster='weighted-batch-mean-empty-partitions',
 task='Repair combined_mean(batches). Each batch is (count,mean), count a nonnegative integer. Combine using sum(count*mean)/sum(count). Ignore empty batches even if their mean is None. Return None when total count is zero. Preserve the input.',
 buggy='def combined_mean(batches):\n    return sum(m for n,m in batches)/len(batches) if batches else None\n',
 gold='def combined_mean(batches):\n    total=sum(n for n,m in batches)\n    return sum(n*m for n,m in batches if n)/total if total else None\n',
 mutant='def combined_mean(batches):\n    nonempty=[m for n,m in batches if n]\n    return sum(nonempty)/len(nonempty) if nonempty else None\n',
 tests='for b,w in [([],None),([(0,None)],None),([(1,2),(3,10)],8),([(0,None),(2,4)],4),([(2,-3),(1,6)],0),([(2,1.5),(2,2.5)],2)]:\n    before=repr(b)\n    assert solution.combined_mean(b)==w\n    assert repr(b)==before\n'),
 'verify-evidence-sequence': dict(domain='verification',cluster='contiguous-event-evidence-terminal-marker',
 task='Repair complete(run,last,events). last is a nonnegative integer. Each event is (run_id,sequence,status). For the requested run require exactly one event at each integer sequence 0 through last and no other sequence. Earlier events must have status="ok" and the last status="done". Duplicate sequence numbers invalidate evidence even when statuses agree. Ignore events for other runs. Return a bool.',
 buggy='def complete(run,last,events):\n    return any(r==run and n==last and s=="done" for r,n,s in events)\n',
 gold='def complete(run,last,events):\n    rows=[(n,s) for r,n,s in events if r==run]\n    return len(rows)==last+1 and sorted(rows)==[(n,"done" if n==last else "ok") for n in range(last+1)]\n',
 mutant='def complete(run,last,events):\n    rows={(n,s) for r,n,s in events if r==run}\n    return rows=={(n,"done" if n==last else "ok") for n in range(last+1)}\n',
 tests='for last,e,w in [(0,[],False),(0,[("r",0,"done")],True),(1,[("r",1,"done")],False),(1,[("r",1,"done"),("r",0,"ok")],True),(1,[("r",0,"ok"),("r",1,"done"),("r",0,"ok")],False),(1,[("r",0,"fail"),("r",1,"done")],False),(0,[("r",0,"done"),("x",9,"fail")],True),(0,[("r",0,"done"),("r",1,"ok")],False)]:\n    assert solution.complete("r",last,e) is w\n'),
 'property-interval-union': dict(domain='property',cluster='canonical-closed-interval-union-idempotence',
 task='Repair merge_intervals(intervals). Input is a list of integer (start,end) tuples with start<=end. Return a sorted list of tuples for their canonical closed-interval union, merging overlaps and shared endpoints, but not merely adjacent integer endpoints such as (1,2),(3,4). Do not mutate input. Empty input gives [].',
 buggy='def merge_intervals(intervals):\n    return sorted(intervals)\n',
 gold='def merge_intervals(intervals):\n    out=[]\n    for a,b in sorted(intervals):\n        if out and a<=out[-1][1]:\n            out[-1]=(out[-1][0],max(out[-1][1],b))\n        else:\n            out.append((a,b))\n    return out\n',
 mutant='def merge_intervals(intervals):\n    out=[]\n    for a,b in sorted(intervals):\n        if out and a<out[-1][1]:\n            out[-1]=(out[-1][0],max(out[-1][1],b))\n        else:\n            out.append((a,b))\n    return out\n',
 tests='for xs,w in [([],[]),([(1,2),(2,4)],[(1,4)]),([(3,4),(1,2)],[(1,2),(3,4)]),([(1,9),(2,3)],[(1,9)]),([(0,0),(0,0)],[(0,0)]),([(-4,-1),(-2,2)], [(-4,2)])]:\n    before=list(xs)\n    y=solution.merge_intervals(xs)\n    assert y==w and xs==before\n    assert solution.merge_intervals(y)==y\n    assert solution.merge_intervals(list(reversed(xs)))==y\n    assert all(type(p) is tuple for p in y)\n'),
 'mcp-text-content-projection': dict(domain='mcp',cluster='tool-result-text-block-order-preservation',
 task='Repair text_blocks(result). This local consumer accepts a dict with content a list of dict blocks. Extract the text string from every block whose type is "text", in original order, retaining empty strings and duplicates. Ignore non-text blocks. Raise ValueError for a malformed envelope, non-dict block, or text block whose text is absent or not a string. Other fields are allowed. Return a list without mutating input. This is the local consumer contract, not a full MCP validator.',
 buggy='def text_blocks(result):\n    return list({b["text"] for b in result["content"] if b.get("type")=="text" and b.get("text")})\n',
 gold='def text_blocks(result):\n    if not isinstance(result,dict) or not isinstance(result.get("content"),list):\n        raise ValueError("content")\n    out=[]\n    for b in result["content"]:\n        if not isinstance(b,dict):\n            raise ValueError("block")\n        if b.get("type")=="text":\n            if not isinstance(b.get("text"),str):\n                raise ValueError("text")\n            out.append(b["text"])\n    return out\n',
 mutant='def text_blocks(result):\n    if not isinstance(result,dict) or not isinstance(result.get("content"),list):\n        raise ValueError("content")\n    out=[]\n    for b in result["content"]:\n        if not isinstance(b,dict):\n            raise ValueError("block")\n        if b.get("type")=="text":\n            if not isinstance(b.get("text"),str):\n                raise ValueError("text")\n            if b["text"]:\n                out.append(b["text"])\n    return out\n',
 tests='for r,w in [({"content":[]},[]),({"content":[{"type":"text","text":"b"},{"type":"image","data":"x"},{"type":"text","text":""},{"type":"text","text":"b"}]},["b","","b"])]:\n    before=repr(r)\n    assert solution.text_blocks(r)==w and repr(r)==before\nfor r in [None,{}, {"content":{}},{"content":[None]},{"content":[{"type":"text"}]},{"content":[{"type":"text","text":3}]}]:\n    try:\n        solution.text_blocks(r)\n    except ValueError:\n        pass\n    else:\n        assert False,"must reject malformed input"\n')
}

def main():
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round208_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            path=folder/filename
            if path.exists():
                assert path.read_text()==content
            else:
                path.write_text(content)
        for variant in ('buggy','gold','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    target=ROOT/'outputs/round208_scenario_validation.json'
    target.write_text(json.dumps(dict(new_scenes=4,model_generations=0,
        independent_review=0,development_authored=46,traces=traces),indent=2)+'\n')
    (ROOT/'ROUND208_SCENARIO_EXPANSION_2026-11-09.md').write_text(
        '# R208：开发场景增加至46个\n\n新增加权批均值、连续事件证据、闭区间规范并集、工具文本块提取四个功能契约。12次真实隔离执行：4参考解通过，4缺陷解及4针对性变异解失败。\n\n'
        '这些是作者构造的公开开发探针，不是外部基准或独立测试。领域只是作者提案；独立关系审核0，模型生成0。累计作者场景46/96，校准0/64，最终0/256。\n\n'
        'R203已集成及分词预检的仍为42题；新增四题尚未集成。R191正在运行的冻结22题、提示、评分器与队列未改动。测试覆盖有限，拒绝所选变异不等于穷尽实现正确性。\n',encoding='utf-8')
    print(json.dumps(dict(scenes=4,isolated_executions=len(traces),passed=True)))

if __name__=='__main__':
    main()
