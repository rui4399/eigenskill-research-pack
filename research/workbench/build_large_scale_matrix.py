from __future__ import annotations
import argparse, hashlib, json, random
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent.parent
sys.path.insert(0,str(ROOT))
import skill_interaction_probe as probe

def main():
 p=argparse.ArgumentParser(); p.add_argument('--skills',required=True); p.add_argument('--out',required=True); p.add_argument('--task-repeats',type=int,default=1); p.add_argument('--seed',type=int,default=20261107); a=p.parse_args()
 inv=json.loads(Path(a.skills).read_text(encoding='utf-8-sig'))
 skills=inv['skills']; rng=random.Random(a.seed); rng.shuffle(skills)
 tasks=probe.rebalance_answer_positions(probe.TASKS)
 conditions=['none','format-control','correct','wrong']
 rows=[]
 for si,s in enumerate(skills):
  for t in tasks:
   for rep in range(a.task_repeats):
    for c in conditions:
     rows.append({'skill_index':si,'skill_path':s['path'],'skill_sha256':s['sha256'],'task_id':t['id'],'task_domain':t['id'].split('_')[0],'repeat':rep,'condition':c})
 out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
 with out.open('w',encoding='utf-8') as f:
  for row in rows: f.write(json.dumps(row,ensure_ascii=False)+'\n')
 summary={'seed':a.seed,'skills':len(skills),'base_tasks':len(tasks),'task_repeats':a.task_repeats,'conditions':conditions,'rows':len(rows),'unique_skill_sha256':len({s['sha256'] for s in skills}),'matrix_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
 out.with_suffix('.summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
