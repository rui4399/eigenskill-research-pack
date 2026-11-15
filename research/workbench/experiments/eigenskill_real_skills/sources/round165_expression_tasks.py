import ast, json, math, operator
from pathlib import Path
from round163_open_tasks import SKILLS
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}
CMP={ast.Lt:operator.lt,ast.LtE:operator.le,ast.Gt:operator.gt,ast.GtE:operator.ge,ast.Eq:operator.eq}
def interpret(s,env):
    if len(s)>256: raise ValueError('expression_too_long')
    tree=ast.parse(s,mode='eval')
    if sum(1 for _ in ast.walk(tree))>80: raise ValueError('expression_too_complex')
    def go(n):
        if isinstance(n,ast.Expression): return go(n.body)
        if isinstance(n,ast.Constant) and type(n.value) in (int,float,bool): return n.value
        if isinstance(n,ast.Name) and n.id in env: return env[n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](go(n.left),go(n.right))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)): return -go(n.operand) if isinstance(n.op,ast.USub) else go(n.operand)
        if isinstance(n,ast.Compare):
            vals=[go(n.left)]+[go(x) for x in n.comparators]
            return all(CMP[type(op)](a,b) for a,op,b in zip(vals,n.ops,vals[1:]))
        if isinstance(n,ast.IfExp): return go(n.body) if go(n.test) else go(n.orelse)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('min','max') and not n.keywords and 1<len(n.args)<5: return {'min':min,'max':max}[n.func.id](*[go(x) for x in n.args])
        raise ValueError('unsupported_expression')
    value=go(tree)
    if type(value) not in (int,float,bool) or not math.isfinite(value) or abs(value)>1e12: raise ValueError('invalid_result')
    return value
SPECS=[
 ('page','start+size-1','start+size','size+start','Return the exclusive end index for a slice starting at start with size elements.',[{'start':a,'size':b} for a,b in [(0,1),(0,3),(3,3),(10,2)]]),
 ('clamp','min(x,low)','max(low,min(x,high))','min(high,max(low,x))','Clamp x to the inclusive interval [low,high].',[{'x':x,'low':0,'high':10} for x in [-3,0,4,10,12]]),
 ('discount','price-rate','price*(1-rate/100)','price*(100-rate)/100','Return price after a percentage discount rate (0 to 100).',[{'price':p,'rate':r} for p,r in [(100,20),(50,10),(200,0),(40,100)]]),
 ('temperature','c*9/5','c*9/5+32','32+1.8*c','Convert Celsius c to Fahrenheit.',[{'c':c} for c in [-40,0,20,100]]),
 ('midpoint','a+b/2','(a+b)/2','a/2+b/2','Return the arithmetic midpoint of numbers a and b.',[{'a':a,'b':b} for a,b in [(2,8),(-4,6),(0,0),(9,3)]]),
 ('expiry','now>deadline','now>=deadline','deadline<=now','Return a boolean: expired exactly when now is at or past deadline.',[{'now':n,'deadline':10} for n in [9,10,11]]),
 ('ceildiv','n//size','(n+size-1)//size','-(-n//size)','Return the number of containers needed for n items, capacity size. n>=0 and size>0.',[{'n':n,'size':s} for n,s in [(0,3),(1,3),(3,3),(4,3),(7,2)]]),
 ('inside','low<x<high','low<=x<=high','high>=x>=low','Return boolean membership in inclusive interval [low,high].',[{'x':x,'low':0,'high':10} for x in [-1,0,5,10,11]])]
TASKS=[]
for name,bug,gold,equiv,contract,inputs in SPECS:
    TASKS.append(dict(id='dev165-'+name,skill=SKILLS[0],prompt=f'Repair a pure Python expression. Contract: {contract} Buggy expression: {bug}. Use only the supplied variable names, numeric constants, arithmetic, comparisons, conditional expressions and min/max. Return JSON {{"expression": "your replacement"}}.',bug=bug,gold=gold,equivalent=equiv,fixtures=[dict(inputs=e,expected=interpret(gold,e)) for e in inputs]))
def grade(task,output):
    try: v=json.loads(output)
    except (ValueError,TypeError): return dict(parseable=False,success=False,reason='invalid_json')
    try:
        if type(v) is not dict or set(v)!={'expression'} or type(v['expression']) is not str: raise ValueError('invalid_contract')
        for f in task['fixtures']:
            got=interpret(v['expression'],f['inputs']); expected=f['expected']
            if (type(expected) is bool and type(got) is not bool) or (type(expected) is not bool and type(got) is bool) or not math.isclose(got,expected,rel_tol=1e-9,abs_tol=1e-9): return dict(parseable=True,success=False,reason='fixture_failed')
        return dict(parseable=True,success=True,reason='all_fixed_fixtures_passed')
    except Exception as e: return dict(parseable=True,success=False,reason=type(e).__name__)
def freeze(root):
    p=Path(root)/'data/round165_expression_development.json'
    content=json.dumps(TASKS,indent=2)+'\n'
    if p.exists() and p.read_text()!=content: raise ValueError('frozen_dataset_changed')
    if not p.exists(): p.write_text(content)
    return p
if __name__=='__main__':
    checks=0
    for t in TASKS:
        for expr,want in [(t['gold'],True),(t['equivalent'],True),(t['bug'],False),('__import__("os")',False),('True',False)]:
            assert grade(t,json.dumps({'expression':expr}))['success']==want,(t['id'],expr)
            checks+=1
    freeze(Path(__file__).resolve().parents[1])
    print(f'{checks} grader checks passed; 8 development tasks frozen')
