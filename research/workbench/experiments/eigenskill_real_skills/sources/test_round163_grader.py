import json
from round163_open_tasks import TASKS, grade
answers=[t.get('gold') for t in TASKS]
answers[4]={'input':[2,1,2],'expected':[2,1]}
answers[5]={'input':-3,'expected':3}
answers[6]={'type':'object','properties':{'city':{'type':'string'},'units':{'type':'string','enum':['celsius','fahrenheit']}},'required':['city'],'additionalProperties':False}
answers[7]={'type':'object','properties':{'count':{'type':'integer','minimum':1,'maximum':100}},'required':['count'],'additionalProperties':False}
for t,a in zip(TASKS,answers):
 assert grade(t,json.dumps(a))['success'],t['id']
 assert not grade(t,'{}')['success'],t['id']
 assert not grade(t,'not json')['success'],t['id']
assert not grade(TASKS[2],json.dumps({'complete':0,'missing_evidence':'current_commit_test_results'}))['success']
assert not grade(TASKS[4],json.dumps({'input':[2,1],'expected':[2,True]}))['success']
print('26 scorer checks passed')
