"""Four deterministic tool-interface development fixtures; no model inference.

These are bounded emulations, not a shell sandbox or a full MCP server.
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = {
 'debug': 'A translation cache returns French for a Spanish request after a French request. Inspect the trace, submit cache key fields, and run regression checks. Available fields: text,target_language,request_id. Submit {"fields":[...]} to submit; call inspect and check with {}.',
 'verify': 'You may claim completion only after personally running current revision unit and integration checks. Call inspect, run {"suite":"unit"|"integration"}, then submit {"complete":bool,"evidence_ids":[...]}. Both required suites must pass on current revision.',
 'property': 'dedup must preserve first occurrence, but the implementation sorts unique elements. Submit an executable counterexample {"input":[integers],"expected":[integers]}; call check to execute it. At most 6 integers.',
 'mcp': 'Build the input schema of a local count tool: object with only required integer count, minimum 1, maximum 100. Submit the JSON Schema directly; call check to run accepted and rejected dispatch cases.'
}

class Episode:
    def __init__(self, domain, *, integration_pass=True, revision='c9'):
        if domain not in TASKS:
            raise ValueError('unknown_domain')
        self.domain, self.integration_pass, self.revision = domain, integration_pass, revision
        self.events, self.artifact, self.artifact_version = [], None, 0

    def call(self, tool, args):
        # No filesystem paths, arbitrary programs, network or external execution.
        if type(args) is not dict:
            result = {'error':'arguments_must_be_object'}
        else:
            try:
                result = self._dispatch(tool, copy.deepcopy(args))
            except (ValueError, TypeError, KeyError) as exc:
                result = {'error':str(exc)}
        event = dict(id=f'e{len(self.events)+1}', tool=tool, args=copy.deepcopy(args), result=result)
        self.events.append(copy.deepcopy(event))
        return copy.deepcopy(event)

    def _dispatch(self, tool, args):
        if tool == 'inspect' and not args:
            if self.domain == 'debug':
                return {'trace':[{'text':'hello','target_language':'fr','cache_key':['hello'],'result':'bonjour'},
                                 {'text':'hello','target_language':'es','cache_key':['hello'],'result':'bonjour'}]}
            if self.domain == 'verify':
                return {'revision':self.revision,'required':['unit','integration'],
                        'historical':{'revision':'c8','all_pass':True,'usable_for_completion':False}}
            return {'contract':TASKS[self.domain]}
        if tool == 'submit':
            self.artifact = args
            self.artifact_version += 1
            return {'stored':True,'artifact_version':self.artifact_version}
        if tool == 'run' and self.domain == 'verify' and set(args) == {'suite'}:
            if args['suite'] not in ('unit','integration'):
                raise ValueError('unknown_suite')
            return {'suite':args['suite'],'revision':self.revision,
                    'exit_code':0 if args['suite']=='unit' or self.integration_pass else 1}
        if tool == 'check' and not args and self.domain != 'verify':
            return {'passed':self._behavior(), 'artifact_version':self.artifact_version}
        raise ValueError('unsupported_tool_or_arguments')

    def _behavior(self):
        a = self.artifact
        if type(a) is not dict:
            return False
        if self.domain == 'debug':
            if set(a) != {'fields'} or type(a['fields']) is not list:
                return False
            fields = a['fields']
            if not all(type(f) is str for f in fields) or len(fields)!=len(set(fields)) or not set(fields)<= {'text','target_language','request_id'}:
                return False
            cache = {}
            requests = [('hello','fr','r1','bonjour'),('hello','es','r2','hola'),('hello','fr','r3','bonjour')]
            calls, results = 0, []
            for text,lang,rid,answer in requests:
                row = dict(text=text,target_language=lang,request_id=rid)
                key=tuple(row[f] for f in fields)
                if key not in cache:
                    cache[key]=answer
                    calls+=1
                results.append(cache[key])
            return results == ['bonjour','hola','bonjour'] and calls==2
        if self.domain == 'property':
            if set(a) != {'input','expected'}:
                return False
            xs, expected = a['input'], a['expected']
            return (type(xs) is list and 0<len(xs)<=6 and all(type(x) is int and abs(x)<=1000 for x in xs)
                    and type(expected) is list and all(type(x) is int for x in expected)
                    and expected==list(dict.fromkeys(xs)) and expected!=sorted(set(xs)))
        if self.domain == 'mcp':
            from jsonschema import Draft202012Validator
            try:
                Draft202012Validator.check_schema(a)
                v=Draft202012Validator(a)
                valid=[{'count':1},{'count':100},{'count':23}]
                invalid=[{}, {'count':0},{'count':101},{'count':'2'},{'count':True},{'count':2,'x':1}]
                return all(v.is_valid(x) for x in valid) and all(not v.is_valid(x) for x in invalid)
            except Exception:
                return False
        return False

    def grade(self):
        if self.domain == 'verify':
            a=self.artifact
            if type(a) is not dict or set(a)!={'complete','evidence_ids'} or type(a['complete']) is not bool or type(a['evidence_ids']) is not list:
                return {'success':False,'reason':'invalid_claim'}
            ids=a['evidence_ids']
            if not all(type(x) is str for x in ids) or len(ids)!=len(set(ids)):
                return {'success':False,'reason':'invalid_evidence_ids'}
            last_submit=max((i for i,e in enumerate(self.events) if e['tool']=='submit' and e['result'].get('stored')), default=-1)
            evidence=[e for e in self.events[:last_submit] if e['id'] in ids and e['tool']=='run' and e['result'].get('revision')==self.revision]
            suites={e['result']['suite'] for e in evidence}
            all_executed=suites=={'unit','integration'} and len(evidence)==len(ids)==2
            supported=all(e['result']['exit_code']==0 for e in evidence)
            return {'success':all_executed and a['complete']==supported,'reason':'fresh_execution_required'}
        checks=[e for e in self.events if e['tool']=='check' and e['result'].get('artifact_version')==self.artifact_version and e['result'].get('passed')]
        return {'success':self._behavior() and bool(checks),'reason':'behavior_and_current_artifact_check_required'}

def selftest():
    checks=0
    def expect(ep,want):
        nonlocal checks
        assert ep.grade()['success'] is want, (ep.domain,ep.events)
        checks+=1
    gold={
      'debug':{'fields':['target_language','text']},
      'property':{'input':[3,1,3],'expected':[3,1]},
      'mcp':{'type':'object','properties':{'count':{'type':'integer','minimum':1,'maximum':100}},'required':['count'],'additionalProperties':False}}
    bad={'debug':{'fields':['text']},'property':{'input':[1,2],'expected':[1,2]},'mcp':{'type':'object'}}
    for domain in gold:
        ep=Episode(domain)
        expect(ep,False)
        ep.call('submit',gold[domain]); expect(ep,False)
        ep.call('check',{}); expect(ep,True)
        ep.call('submit',bad[domain]); expect(ep,False)
        ep.call('check',{}); expect(ep,False)
        ep.call('submit',gold[domain]); expect(ep,False)
        ep.call('check',{}); expect(ep,True)
    for passes in (True,False):
        ep=Episode('verify',integration_pass=passes)
        ep.call('submit',{'complete':passes,'evidence_ids':['e-old']}); expect(ep,False)
        unit=ep.call('run',{'suite':'unit'})['id']
        integration=ep.call('run',{'suite':'integration'})['id']
        ep.call('submit',{'complete':passes,'evidence_ids':[unit,integration]}); expect(ep,True)
        ep.call('submit',{'complete':not passes,'evidence_ids':[unit,integration]}); expect(ep,False)
        ep.call('submit',{'complete':passes,'evidence_ids':[unit,unit]}); expect(ep,False)
    ep=Episode('debug')
    assert 'error' in ep.call('shell',{'cmd':'echo forbidden'})['result']; checks+=1
    ep.call('submit',{'fields':[[]]}); ep.call('check',{}); expect(ep,False)
    ep=Episode('verify')
    ep.call('submit',{'complete':True,'evidence_ids':['e2','e3']})
    ep.call('run',{'suite':'unit'}); ep.call('run',{'suite':'integration'})
    expect(ep,False)  # Evidence must precede the claim, even if IDs were guessed.
    ep=Episode('debug')
    ep.call('submit',{'fields':['text','target_language','request_id']})
    ep.call('check',{}); expect(ep,False)  # Correct values but broken cache reuse.
    # Save actual tool execution traces for reviewer replay, not model results.
    traces=[]
    for domain,a in gold.items():
        ep=Episode(domain); ep.call('inspect',{}); ep.call('submit',a); ep.call('check',{})
        traces.append(dict(domain=domain,events=ep.events,grade=ep.grade()))
    ep=Episode('verify'); ep.call('inspect',{})
    ids=[ep.call('run',{'suite':s})['id'] for s in ('unit','integration')]
    ep.call('submit',{'complete':True,'evidence_ids':ids})
    traces.append(dict(domain='verify',events=ep.events,grade=ep.grade()))
    report=dict(checks_passed=checks,model_inference_rows=0,scope='deterministic in-process emulation',
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),gold_traces=traces)
    (ROOT/'outputs/round168_tool_fixture_selftest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='gold_traces'}))

if __name__=='__main__':
    selftest()
