"""R271 model loop contract. A model backend must implement count() and generate()."""
import json
from round271_workflow_engine import ModelBudget,MAX_TOOL_CALLS,digest,diagnostic_process_flags,verified_workflow_completion

def run_instance(workflow,backend,initial_messages,context_limit):
    """Run one isolated Workflow. No backend or fixture is implicitly shared."""
    budget=ModelBudget(context_limit)
    messages=list(initial_messages)
    trace=[];termination=None;score=None
    while not workflow.closed:
        if budget.rounds or workflow.calls>=MAX_TOOL_CALLS:
            if budget.rounds>=10 or workflow.calls>=MAX_TOOL_CALLS:
                termination='budget';score=workflow.timeout_submit();break
            workflow.next_round()
        serialized=json.dumps(messages,ensure_ascii=False,sort_keys=True)
        try:
            prompt_tokens=backend.count(messages)
            allowance=budget.preflight(prompt_tokens)
        except (AssertionError,ValueError,RuntimeError) as exc:
            trace.append(dict(prompt_sha256=digest(serialized.encode()),error=type(exc).__name__+': '+str(exc)))
            termination='context_or_token_budget';score=workflow.timeout_submit();break
        try:
            raw,generated_tokens=backend.generate(messages,allowance)
        except Exception as exc:
            termination='backend_error';trace.append(dict(prompt_sha256=digest(serialized.encode()),prompt_tokens=prompt_tokens,error=type(exc).__name__+': '+str(exc)))
            score=workflow.timeout_submit();break
        try:budget.record(generated_tokens)
        except (AssertionError,ValueError) as exc:
            trace.append(dict(prompt_sha256=digest(serialized.encode()),error=type(exc).__name__+': '+str(exc)))
            termination='backend_token_accounting_error';score=workflow.timeout_submit();break
        entry=dict(prompt_sha256=digest(serialized.encode()),prompt_tokens=prompt_tokens,allowance=allowance,raw_output=raw,generated_tokens=generated_tokens)
        if hasattr(backend,'last_stopped_on_tool_boundary'):
            entry['stopped_on_tool_boundary']=backend.last_stopped_on_tool_boundary
        trace.append(entry)
        messages.append(dict(role='assistant',content=raw))
        try:
            action=backend.parse_action(raw) if hasattr(backend,'parse_action') else json.loads(raw)
            if not isinstance(action,dict) or set(action)!={'op','args'} or not isinstance(action['op'],str) or not isinstance(action['args'],dict):
                raise ValueError('expected {op,args} JSON object')
            entry['parsed_action']=action
            result=workflow.call(action['op'],**action['args'])
            messages.append(dict(role='tool',content=json.dumps(result,ensure_ascii=False,sort_keys=True)))
            if action['op']=='submit':termination='submit';score=result
        except (ValueError,KeyError,AssertionError,TypeError) as exc:
            error=dict(error=type(exc).__name__+': '+str(exc))
            messages.append(dict(role='tool',content=json.dumps(error)))
            entry['action_error']=error
    return dict(termination=termination,score=score,vwc=verified_workflow_completion(workflow.domain,score,workflow.log),
                process=diagnostic_process_flags(workflow.log),generated_tokens=budget.used,decisions=budget.rounds,
                tool_log=workflow.log,model_trace=trace,final_messages=messages,
                final_snapshot={name:(workflow.work/name).read_text(encoding='utf-8') if (workflow.work/name).exists() else None
                                for name in sorted(workflow.readable|workflow.writable)})

def selfcheck():
    import tempfile
    from pathlib import Path
    from round271_workflow_engine import Workflow
    class ScriptedBackend:
        def __init__(self,actions):self.actions=iter(actions)
        def count(self,messages):return len(json.dumps(messages))//4+1
        def generate(self,messages,allowance):return json.dumps(next(self.actions)),24
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);fixture=root/'fixture';fixture.mkdir()
        (fixture/'TASK.md').write_text('Repair value.')
        (fixture/'solution.py').write_text('def value(x):return x-1\n')
        (fixture/'public_tests.py').write_text('import sys;sys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n')
        hidden=root/'hidden.py';hidden.write_text((fixture/'public_tests.py').read_text())
        actions=[dict(op='read_file',args=dict(path='TASK.md')),dict(op='run_public_tests',args={}),dict(op='write_file',args=dict(path='solution.py',content='def value(x):return x+1\n')),dict(op='run_public_tests',args={}),dict(op='submit',args={})]
        workflow=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'])
        try:
            result=run_instance(workflow,ScriptedBackend(actions),[dict(role='user',content='Repair value.')],8192)
            assert result['score']['hidden_pass'] and result['vwc'] and result['decisions']==5
            assert len(result['final_messages'])==11 and result['termination']=='submit'
            print(json.dumps(dict(scripted_decisions=result['decisions'],hidden_pass=True,vwc=True,model_generations=0)))
        finally:workflow.close()

if __name__=='__main__':selfcheck()
