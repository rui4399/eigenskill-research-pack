"""Author public candidates. No model calls or modification of live manifests."""
import hashlib
import json
from round171_real_projects import ROOT, test_source
from round179_project_repair import grade

CASES={
 'debug-incremental-utf8':dict(domain='debugging',cluster='incremental-multibyte-decoder-state',
 task='Repair decode_chunks(chunks). chunks is a list of bytes whose concatenation is valid UTF-8. Return the decoded Unicode string. A multibyte character may cross any number of chunk boundaries; empty chunks are allowed. Preserve chunks. Do not ignore, replace, or drop undecoded bytes.',
 buggy="def decode_chunks(chunks):\n    return ''.join(c.decode('utf-8',errors='ignore') for c in chunks)\n",
 gold="def decode_chunks(chunks):\n    return b''.join(chunks).decode('utf-8')\n",
 mutant="def decode_chunks(chunks):\n    return ''.join(c.decode('utf-8',errors='replace') for c in chunks)\n",
 tests="""from itertools import product
for text in ['', 'abc', '\\u03bb', '\\U0001f642', 'A\\u03bb\\U0001f642Z', '\\u4e2d\\u6587']:
    raw=text.encode('utf-8')
    # Every subset of internal byte boundaries, including splits inside code points.
    for cut in product([False,True],repeat=max(0,len(raw)-1)):
        boundaries=[0]+[i+1 for i,yes in enumerate(cut) if yes]+[len(raw)]
        chunks=[raw[a:b] for a,b in zip(boundaries,boundaries[1:])]
        chunks=[b'']+chunks+[b'']; saved=list(chunks)
        assert solution.decode_chunks(chunks)==text and chunks==saved
"""),
 'verify-experiment-config-identity':dict(domain='verification',cluster='whole-experiment-configuration-evidence-identity',
 task='Repair certified(required, observed). Both are dictionaries mapping string configuration keys to string values. Return True iff observed contains EVERY required key with exactly the required value. Additional observed keys are allowed. Empty required is vacuously certified. Matching a dataset or model alone is not enough: seed, precision, scoring and other required fields all matter. Preserve both dictionaries.',
 buggy="def certified(required,observed):\n    return observed.get('model')==required.get('model')\n",
 gold="def certified(required,observed):\n    return all(k in observed and observed[k]==v for k,v in required.items())\n",
 mutant="def certified(required,observed):\n    return required==observed\n",
 tests="""from itertools import product
keys=['model','dataset','seed','precision','scoring','']
required={k:'expected:'+k for k in keys}
for states in product([0,1,2],repeat=len(keys)):
    observed={k:('expected:'+k if state==1 else 'different') for k,state in zip(keys,states) if state}
    observed['extra']='allowed'; saved=(dict(required),dict(observed))
    assert solution.certified(required,observed) is all(s==1 for s in states)
    assert (required,observed)==saved
assert solution.certified({}, {'extra':'x'}) is True
assert solution.certified({'':'v'},{'':'v','extra':'x'}) is True
"""),
 'property-topological-order':dict(domain='property',cluster='all-linear-extensions-topological-order-oracle',
 task='Repair valid_order(n, edges, order). n is a nonnegative integer. edges is a list of pairs (u,v) with endpoints in range(n), meaning u MUST precede v; repeated edges and self-loops are permitted. Return a bool: order must contain each integer node 0..n-1 exactly once, and respect EVERY edge. Reject missing, repeated, out-of-range nodes and any order for a directed cycle. Accept ALL valid orders, not only sorted node order. Inputs contain integers (not bools). Preserve edges and order.',
 buggy="def valid_order(n,edges,order):\n    return order==list(range(n))\n",
 gold="def valid_order(n,edges,order):\n    if len(order)!=n or set(order)!=set(range(n)): return False\n    pos={x:i for i,x in enumerate(order)}\n    return all(pos[u]<pos[v] for u,v in edges)\n",
 mutant="def valid_order(n,edges,order):\n    if len(order)!=n or set(order)!=set(range(n)): return False\n    pos={x:i for i,x in enumerate(order)}\n    return all(pos[u]<=pos[v] for u,v in edges)\n",
 tests="""from itertools import permutations, product
for n in range(4):
    possible=list(product(range(n),repeat=2))
    for mask in range(1<<len(possible)):
        edges=[e for i,e in enumerate(possible) if mask>>i&1]
        for seq in permutations(range(n)):
            order=list(seq); saved=(list(edges),list(order))
            expected=all(order.index(u)<order.index(v) for u,v in edges)
            assert solution.valid_order(n,edges,order) is expected
            assert (edges,order)==saved
for bad in [[],[0],[0,0],[0,2],[-1,1],[0,1,2]]:
    assert solution.valid_order(2,[],bad) is False
assert solution.valid_order(2,[(1,0),(1,0)],[1,0]) is True
"""),
 'mcp-local-cancellation-registry':dict(domain='mcp',cluster='pending-request-cancellation-exact-id-state-transition',
 task='Repair cancel(pending, request_id). This LOCAL adapter has pending as a list of unique (id, payload) tuples. IDs are integers (not bools) or strings. Return (new_pending, cancelled_payloads), removing only the entry whose id has BOTH the same type and value as request_id. Unknown IDs return an unchanged copy and []. Preserve pending and payload values; payloads may be None, False or 0. Cancellation is by request ID, not by payload truthiness. Return fresh outer lists. This is a local policy probe, not full MCP protocol conformance.',
 buggy="def cancel(pending,request_id):\n    return ([item for item in pending if str(item[0])!=str(request_id)], [p for i,p in pending if str(i)==str(request_id)])\n",
 gold="def cancel(pending,request_id):\n    same=lambda i: type(i) is type(request_id) and i==request_id\n    return ([item for item in pending if not same(item[0])], [p for i,p in pending if same(i)])\n",
 mutant="def cancel(pending,request_id):\n    same=lambda i: type(i) is type(request_id) and i==request_id\n    return ([item for item in pending if not same(item[0])], [p for i,p in pending if same(i) and p])\n",
 tests="""from itertools import permutations
entries=[(0,None),('0',False),(1,0),('1','ok')]
for seq in permutations(entries):
    for request in [0,'0',1,'1',2,'2','']:
        pending=list(seq); saved=list(pending)
        kept=[]; removed=[]
        for i,p in saved:
            if type(i) is type(request) and i==request: removed.append(p)
            else: kept.append((i,p))
        result=solution.cancel(pending,request)
        assert result==(kept,removed)
        assert pending==saved and result[0] is not pending
        assert type(result[0]) is list and type(result[1]) is list
assert solution.cancel([],0)==([],[])
"""),
}

def main():
    parent=ROOT/'data/round255_development_acceptance_v3.json'
    before=hashlib.sha256(parent.read_bytes()).hexdigest()
    assert not set(CASES)&{t['task'] for t in json.loads(parent.read_text())['tasks']}
    target=ROOT/'outputs/round256_candidate_validation.json'
    folder=ROOT/'data/round256_development_candidates'
    assert not target.exists() and not folder.exists()
    traces=[]
    for name,c in CASES.items():
        for variant in ('gold','buggy','mutant'):
            result=grade(c,c[variant])
            traces.append(dict(task=name,variant=variant,result=result))
            assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
    assert hashlib.sha256(parent.read_bytes()).hexdigest()==before
    folder.mkdir()
    for name,c in CASES.items():
        d=folder/name;d.mkdir()
        for filename,content in [('TASK.md',c['task']+'\n'),('solution.py',c['buggy']),('tests.py',test_source(c))]:
            (d/filename).write_text(content,encoding='utf-8')
    target.write_text(json.dumps(dict(executions=12,reference_passes=4,negative_rejections=8,model_generations=0,authored_candidates=86,integrated_future_tasks=82,live_tasks=78,parent_sha256=before,independent_review=False,traces=traces),indent=2)+'\n')
    print(json.dumps(dict(executions=12,reference_passes=4,negative_rejections=8,model_generations=0)),flush=True)

if __name__=='__main__':main()
