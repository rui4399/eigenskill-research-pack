"""Prepare outcome-free relationship review; do not invent reviewer labels."""
import csv,hashlib,io,json
from round171_real_projects import ROOT,CASES as C171
from round173_cross_domain_projects import CASES as C173
from round181_scenario_expansion import CASES as C181
from round186_scenario_expansion import CASES as C186
from round190_scenario_expansion import CASES as C190
from round183_input_preflight import SKILLS

def main():
    cases={**C171,**C173,**C181,**C186,**C190};assert len(cases)==26
    folder=ROOT/'data/round193_relation_review';folder.mkdir(exist_ok=True)
    texts={s:(ROOT/'data/cross_family_skill_snapshots'/s/'SKILL.md').read_text() for s in SKILLS}
    rows=[]
    for name,c in cases.items():
        for skill in SKILLS:
            rows.append(dict(pair_id=hashlib.sha256((name+'\0'+skill).encode()).hexdigest(),
                task=name,skill=skill,task_requirement=c['task'],
                task_sha256=hashlib.sha256(c['task'].encode()).hexdigest(),
                skill_sha256=hashlib.sha256(texts[skill].encode()).hexdigest(),
                relation=None,confidence=None,quoted_rule=None,rationale=None,
                reviewer_id=None,reviewed_at=None,status='pending'))
    assert len(rows)==len({r['pair_id'] for r in rows})==104
    payload=dict(tasks=26,pairs=104,completed_independent_reviews=0,rows=rows,
        skill_snapshots=texts,scope='author-written functional components; no model outputs or success statistics included')
    text=json.dumps(payload,ensure_ascii=False,indent=2)+'\n'
    target=folder/'review_packet.json'
    if target.exists():assert target.read_text()==text,'refuse overwrite changed packet'
    else:target.write_text(text)
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    csvpath=folder/'review_form.csv'
    if csvpath.exists():assert csvpath.read_text(encoding='utf-8-sig')==stream.getvalue().replace('\r\n','\n'),'refuse overwrite review edits'
    else:csvpath.write_text(stream.getvalue(),encoding='utf-8-sig',newline='')
    print(json.dumps(dict(tasks=26,pairs=104,completed_independent_reviews=0,
        packet_sha256=hashlib.sha256(target.read_bytes()).hexdigest())))

if __name__=='__main__':main()
