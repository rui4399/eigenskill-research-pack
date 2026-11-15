from __future__ import annotations
import argparse, json, re
from pathlib import Path
from collections import defaultdict

def main():
 p=argparse.ArgumentParser();p.add_argument('--inventory',required=True);p.add_argument('--results',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 inv={x['sha256']:x for x in json.loads(Path(a.inventory).read_text(encoding='utf-8-sig'))['skills']}
 rows=[json.loads(x) for x in Path(a.results).read_text(encoding='utf-8').splitlines() if x.strip()]
 skills=sorted({r['skill_sha256'] for r in rows}); tasks=sorted({r['task_id'] for r in rows})
 out=[]
 for h in skills:
  s=inv[h]; path=s['path'].lower(); name=Path(path).parent.name.lower()
  for t in tasks:
   dom=t.split('_')[0]
   relation='Uncertain'; rationale='No defensible automatic relation label from the current skill path and task domain.'
   if dom=='debug' and any(k in path for k in ['debug','audit','test','diagnos','troubleshoot']): relation='Relevant'; rationale='Provisional lexical match to debugging or verification work.'
   elif dom=='verify' and any(k in path for k in ['verify','test','audit','check','quality','review']): relation='Relevant'; rationale='Provisional lexical match to verification or review work.'
   elif dom=='plan' and any(k in path for k in ['plan','project','design','brainstorm','strategy','codex']): relation='Relevant'; rationale='Provisional lexical match to planning or design work.'
   out.append({'skill_sha256':h,'skill_name':name,'skill_path':s['path'],'task_id':t,'task_domain':dom,'relation':relation,'annotation_status':'provisional_lexical','rationale':rationale})
 Path(a.out).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in out),encoding='utf-8')
 print(json.dumps({'skills':len(skills),'tasks':len(tasks),'rows':len(out),'relation_counts':{k:sum(x['relation']==k for x in out) for k in ['Relevant','Irrelevant','Conflicting','Uncertain']}},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
