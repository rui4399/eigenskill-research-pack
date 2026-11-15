import json, pathlib, torch, numpy as np
from collections import defaultdict
try:
 from sklearn.linear_model import LogisticRegression
 from sklearn.preprocessing import StandardScaler
 from sklearn.pipeline import make_pipeline
 from sklearn.metrics import roc_auc_score,accuracy_score
 sklearn_ok=True
except Exception as e: sklearn_ok=False; print('sklearn unavailable',e)
root=pathlib.Path('experiments/eigenskill_real_skills/outputs')
rows=[json.loads(x) for x in (root/'diagnostic_v23_hidden_qwen3_06.jsonl').open(encoding='utf8')]
h=torch.load(root/'diagnostic_v23_hidden_qwen3_06.hidden.pt',map_location='cpu',weights_only=False)
by=defaultdict(dict)
for r in rows: by[(r['task_id'],r['category'])][r['condition']]=r
# base family is first 4 path components: diagnostic_v21_category_XX
families=sorted({tid.rsplit('_',1)[0] for tid,_ in by})
report={}
for rule in ['unknown-only','non-unknown-only']:
 X=[]; y=[]; groups=[]; base=[]
 for (tid,cat),d in by.items():
  if rule not in d or 'format-control' not in d: continue
  fam=tid.rsplit('_',1)[0]
  feats=[]
  for layer in ['7','14','21','28']:
   a=h[f'{tid}|{rule}'][layer].numpy(); b=h[f'{tid}|format-control'][layer].numpy(); diff=a-b
   na=np.linalg.norm(diff); cos=float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))
   feats += [float(na),cos,float(np.linalg.norm(a)),float(np.linalg.norm(b))]
  X.append(feats); y.append(int(d[rule]['correct'])-int(d['format-control']['correct'])); groups.append(fam); base.append((tid,cat))
 X=np.asarray(X); y=np.asarray(y);
 stat={'n':len(y),'positive':int((y>0).sum()),'negative':int((y<0).sum()),'zero':int((y==0).sum()),'layer_stats':{}}
 for li,layer in enumerate(['7','14','21','28']):
  z=X[:,li*4]; stat['layer_stats'][layer]={'mean_norm_y_pos':float(z[y>0].mean()) if (y>0).any() else None,'mean_norm_y_nonpos':float(z[y<=0].mean()),'corr_norm_delta_y':float(np.corrcoef(z,y)[0,1]) if z.std()>0 else 0}
 # binary positive vs not, leave-family-out logistic
 yy=(y>0).astype(int); pred=[]; truth=[]; folds=[]
 if sklearn_ok and len(set(yy))>1:
  for g in sorted(set(groups)):
   tr=np.array([x!=g for x in groups]); te=~tr
   if len(set(yy[tr]))<2: continue
   clf=make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,class_weight='balanced'))
   clf.fit(X[tr],yy[tr]); pred.extend(clf.predict_proba(X[te])[:,1]); truth.extend(yy[te]); folds.append(g)
  if len(set(truth))>1:
   stat['lofo_auc']=float(roc_auc_score(truth,pred));stat['lofo_accuracy']=float(accuracy_score(truth,np.array(pred)>=.5));stat['lofo_families']=len(folds)
  else: stat['lofo_auc']=None
 # baseline using category only
 stat['category_positive_rate']={cat:float(yy[np.array([c==cat for _,c in base])].mean()) for cat in sorted(set(c for _,c in base))}
 report[rule]=stat
print(json.dumps(report,ensure_ascii=False,indent=2))
(root/'diagnostic_v23_hidden_analysis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')

