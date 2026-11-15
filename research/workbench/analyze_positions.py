import json,pathlib,torch,numpy as np
from collections import defaultdict
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
root=pathlib.Path('experiments/eigenskill_real_skills/outputs'); rows=[json.loads(x) for x in (root/'diagnostic_v23_positions_qwen3_06.jsonl').open(encoding='utf8')];h=torch.load(root/'diagnostic_v23_positions_qwen3_06.positions.hidden.pt',map_location='cpu',weights_only=False);by=defaultdict(dict)
for r in rows:by[r['task_id']][r['condition']]=r
for rule in ['unknown-only','non-unknown-only']:
 print(rule)
 for pos in ['question','option_A','option_B','option_C','option_D','sequence']:
  X=[];y=[];groups=[]
  for tid,d in by.items():
   feats=[]
   for l in ['7','14','21','28']:
    a=h[f'{tid}|{rule}'][pos][l].numpy();b=h[f'{tid}|format-control'][pos][l].numpy(); feats += [np.linalg.norm(a-b),np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9)]
   X.append(feats);y.append(int(d[rule]['correct'])-int(d['format-control']['correct'])>0);groups.append(tid.rsplit('_',1)[0])
  X=np.array(X);y=np.array(y);pred=[];truth=[]
  for g in sorted(set(groups)):
   tr=np.array([z!=g for z in groups]);te=~tr
   if len(set(y[tr]))<2:continue
   clf=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,class_weight='balanced'));clf.fit(X[tr],y[tr]);pred.extend(clf.predict_proba(X[te])[:,1]);truth.extend(y[te])
  print(pos,round(float(roc_auc_score(truth,pred)),3))
