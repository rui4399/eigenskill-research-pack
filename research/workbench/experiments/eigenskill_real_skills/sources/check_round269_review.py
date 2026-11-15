"""Read-only structural check of the existing blinded review packet and copies."""
import csv,hashlib,json
from pathlib import Path
from round269_protocol_calibration import ROOT
source=ROOT/'data/round261_relation_review'
target=ROOT/'data/round269_independent_review'
packet=json.loads((source/'review_packet.json').read_text(encoding='utf-8'))
assert len(packet['tasks'])==90 and len(packet['rows'])==360 and packet['completed_independent_reviews']==0
stats={}
for reviewer in ['reviewer_A','reviewer_B']:
    forms={}
    for filename,count in [('review_form.csv',360),('scenario_family_review.csv',90)]:
        original=source/filename; copy=target/reviewer/filename
        assert copy.read_bytes()==original.read_bytes()
        with copy.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
        assert len(rows)==count and all(r['status']=='pending' for r in rows)
        forms[filename]=dict(rows=count,pending=count,sha256=hashlib.sha256(copy.read_bytes()).hexdigest())
    stats[reviewer]=forms
assert (source/'review_packet.json').read_bytes()==(target/'review_packet.json').read_bytes()
result=dict(source_packet_sha256=hashlib.sha256((source/'review_packet.json').read_bytes()).hexdigest(),tasks=90,task_skill_pairs=360,skill_count=4,independent_reviews_completed=0,reviewer_forms=stats,semantic_decisions='pending')
(ROOT/'outputs/round269_review_packet_integrity.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
