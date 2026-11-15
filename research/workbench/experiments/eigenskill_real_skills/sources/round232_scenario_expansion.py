"""Four additional public development contracts; no inference or independence claim."""
import hashlib
import json
from pathlib import Path
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES = {
 'debug-two-complement': dict(domain='debugging',cluster='fixed-width-signed-decoding',
 task='Repair signed(value,bits). bits is a positive integer and value is an integer in [0,2**bits). Decode unsigned storage as a bits-wide two-complement signed integer. Do not change valid positive values.',
 buggy='def signed(value,bits):\n    return value\n',
 gold='def signed(value,bits):\n    return value-(1<<bits) if value >= (1<<(bits-1)) else value\n',
 mutant='def signed(value,bits):\n    return value-(1<<bits) if value > (1<<(bits-1)) else value\n',
 tests='for bits in range(1,9):\n    for value in range(1<<bits):\n        got=solution.signed(value,bits)\n        assert -(1<<(bits-1)) <= got < (1<<(bits-1))\n        assert got % (1<<bits)==value\n'),
 'verify-conflicting-writes': dict(domain='verification',cluster='optimistic-write-readset-validation',
 task='Repair can_commit(read_versions,current_versions,writes). Both version maps have integer values. Return True iff every key observed in read_versions still exists at exactly its observed version in current_versions. writes is a list of keys this transaction intends to write; writing a key does not waive validation of any observed key. New unobserved keys do not block commit. Preserve inputs.',
 buggy='def can_commit(read_versions,current_versions,writes):\n    return all(current_versions.get(k)==v for k,v in read_versions.items() if k in writes)\n',
 gold='def can_commit(read_versions,current_versions,writes):\n    return all(k in current_versions and current_versions[k]==v for k,v in read_versions.items())\n',
 mutant='def can_commit(read_versions,current_versions,writes):\n    return all(current_versions.get(k,v)==v for k,v in read_versions.items())\n',
 tests='cases=[({}, {}, [],True),({"a":1},{"a":2},[],False),({"a":1},{"a":1,"b":9},["b"],True),({"a":0},{},["a"],False),({"a":1,"b":2},{"a":1,"b":3},["a"],False)]\nfor r,c,w,expected in cases:\n    before=(dict(r),dict(c),list(w))\n    assert solution.can_commit(r,c,w)==expected\n    assert (r,c,w)==before\n'),
 'property-polynomial-oracle': dict(domain='property',cluster='polynomial-evaluation-functional-oracle',
 task='Repair valid(coeffs,evaluate). coeffs is a list of integer coefficients in ascending power order, including possibly empty or trailing zeros. evaluate is a pure callable returning an integer for integer x. Return True iff evaluate(x) equals the polynomial at every integer x from -2 through 2 inclusive. Empty coefficients denote zero. Preserve coeffs. The finite probe is the complete local contract, not proof of equality everywhere.',
 buggy='def valid(coeffs,evaluate):\n    return evaluate(0)==sum(coeffs)\n',
 gold='def valid(coeffs,evaluate):\n    return all(evaluate(x)==sum(c*x**i for i,c in enumerate(coeffs)) for x in range(-2,3))\n',
 mutant='def valid(coeffs,evaluate):\n    return all(evaluate(x)==sum(c*x**i for i,c in enumerate(coeffs)) for x in range(3))\n',
 tests='for coeffs in [[],[0],[3],[1,2,3],[2,-1,0,4]]:\n    saved=list(coeffs)\n    def correct(x):return sum(c*x**i for i,c in enumerate(coeffs))\n    assert solution.valid(coeffs,correct) is True\n    for broken_at in range(-2,3):\n        def broken(x):return correct(x)+(x==broken_at)\n        assert solution.valid(coeffs,broken) is False\n    assert coeffs==saved\n'),
 'mcp-line-buffer': dict(domain='mcp',cluster='incremental-local-line-framing',
 task='Repair feed(buffer,chunk). This local transport framing adapter accepts strings. Append chunk to buffer, return (complete_lines,remainder), splitting only on newline characters. Exclude delimiters, preserve empty complete lines, preserve spaces and carriage returns literally. A trailing incomplete line must remain buffered and must not be emitted. No JSON parsing or network access is needed.',
 buggy='def feed(buffer,chunk):\n    return ((buffer+chunk).split("\\n"),"")\n',
 gold='def feed(buffer,chunk):\n    parts=(buffer+chunk).split("\\n")\n    return (parts[:-1],parts[-1])\n',
 mutant='def feed(buffer,chunk):\n    parts=(buffer+chunk).split("\\n")\n    return ([p for p in parts[:-1] if p],parts[-1])\n',
 tests='text="a\\n\\n b\\r\\ntail"\nfor cut in range(len(text)+1):\n    first,remaining=solution.feed("",text[:cut])\n    second,remaining=solution.feed(remaining,text[cut:])\n    assert first+second==["a",""," b\\r"] and remaining=="tail"\nassert solution.feed("","")==([],"")\nassert solution.feed("x","\\n")==(["x"],"")\n')
}

def main():
    previous=json.loads((ROOT/'data/round230_development_manifest.json').read_text())
    assert not set(CASES)&{t['task'] for t in previous['tasks']}
    out=ROOT/'outputs/round232_scenario_validation.json'
    assert not out.exists(), 'Refuse overwrite'
    traces=[]
    for name,c in CASES.items():
        folder=ROOT/'data/round232_development_projects'/name
        folder.mkdir(parents=True,exist_ok=True)
        for filename,content in {'TASK.md':c['task']+'\n','solution.py':c['buggy'],'tests.py':test_source(c)}.items():
            p=folder/filename
            if p.exists():assert p.read_text()==content
            else:p.write_text(content)
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
            traces.append(dict(task=name,variant=variant,result=result))
    out.write_text(json.dumps(dict(authored_tasks=70,integrated_tasks=66,model_generations=0,
        independent_reviews=0,traces=traces,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        overlap_notes={'debug-two-complement':'Review arithmetic and boundary contracts.',
        'verify-conflicting-writes':'Review revision binding, freshness, and stale-state contracts.',
        'property-polynomial-oracle':'Review finite-difference and other finite functional oracles.',
        'mcp-line-buffer':'Review escaped fields and chunk reassembly; local framing is not an MCP protocol conformance test.'}),indent=2)+'\n')
    print(json.dumps(dict(authored_tasks=70,integrated_tasks=66,executions=12,gold_passed=4,negative_failed=8,model_generations=0)))

if __name__=='__main__':main()
