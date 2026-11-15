"""Outcome-free lexical triage, not semantic independence certification."""
import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def terms(text):
    return set(re.findall(r'[a-z][a-z0-9_]*', text.lower()))

def main():
    src = ROOT/'data/round260_development_acceptance_v5.json'
    family_path = ROOT/'data/round243_candidate_scenario_families.json'
    raw = src.read_bytes()
    m = json.loads(raw)
    contracts = {r['task']:r for r in m['supplementary_contracts']}
    task = {r['task']:r for r in m['tasks']}
    assert len(task) == len(contracts) == 90
    families = {r['task']:r['candidate_family'] for r in json.loads(family_path.read_bytes())['assignments']}
    names = sorted(task)
    features = {n:terms(contracts[n]['task_requirement']) for n in names}
    # Inverse document frequency downweights common repair/instruction words.
    import math
    df = Counter(w for s in features.values() for w in s)
    weights = {w:1+math.log((len(names)+1)/(v+1)) for w,v in df.items()}
    pairs=[]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            x,y=features[a],features[b]
            intersection=sum(weights[w] for w in x&y)
            union=sum(weights[w] for w in x|y)
            pairs.append(dict(task_a=a,task_b=b,weighted_token_jaccard=intersection/union if union else 0,
                same_author_family=(families[a]==families[b]) if a in families and b in families else None,
                new_task_in_pair=a not in families or b not in families))
    assert len(pairs)==4005
    nearest=[]
    for n in names:
        ranked=sorted((p for p in pairs if n in (p['task_a'],p['task_b'])),
            key=lambda p:(-p['weighted_token_jaccard'],p['task_a'],p['task_b']))[:3]
        nearest.extend(dict(task=n,neighbor=p['task_b'] if n==p['task_a'] else p['task_a'],
            similarity=p['weighted_token_jaccard'],task_author_family=families.get(n,''),
            neighbor_author_family=families.get(p['task_b'] if n==p['task_a'] else p['task_a'],''),
            review_status='pending') for p in ranked)
    evidence=dict(manifest_sha256=hashlib.sha256(raw).hexdigest(),
        family_sha256=hashlib.sha256(family_path.read_bytes()).hexdigest(),tasks=90,
        pairs_compared=4005,nearest_neighbor_rows=len(nearest),
        author_domain_counts=dict(Counter(r['domain'] for r in task.values())),
        tasks_without_prior_family=sorted(set(names)-set(families)),
        independent_reviews=0,model_outputs_read=False,
        method='IDF-weighted token-set Jaccard over task_requirement only; three nearest per task',
        limitations=['Lexical similarity is not semantic overlap or independence.',
            'Low lexical overlap does not exclude shared algorithms or scenario leakage.',
            'Family membership is author-proposed, not independently reviewed.',
            'No assignments, applicability labels or split membership changed.'],
        top_pairs=sorted(pairs,key=lambda p:(-p['weighted_token_jaccard'],p['task_a'],p['task_b']))[:30])
    out=ROOT/'outputs/round265_overlap_triage.json'
    table=ROOT/'data/round261_relation_review/lexical_neighbors_r265.csv'
    assert not out.exists() and not table.exists()
    with table.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(nearest[0]));writer.writeheader();writer.writerows(nearest)
    evidence['neighbor_csv_sha256']=hashlib.sha256(table.read_bytes()).hexdigest()
    out.write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    saved=json.loads(out.read_bytes())
    with table.open(encoding='utf-8',newline='') as f: readback=list(csv.DictReader(f))
    assert len(readback)==270 and all(r['review_status']=='pending' for r in readback)
    assert src.read_bytes()==raw and saved['tasks']==90
    print(json.dumps({k:saved[k] for k in ('tasks','pairs_compared','nearest_neighbor_rows','author_domain_counts','tasks_without_prior_family')}))

if __name__=='__main__':main()
