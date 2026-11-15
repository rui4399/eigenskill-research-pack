"""R271 multi-turn tool engine prototype. No model inference or independent result."""
import hashlib,json,os,shutil,tempfile,time
from pathlib import Path
from round172_isolated_python import execute

MAX_TOOL_CALLS=12
MAX_ROUNDS=10
MAX_READ_BYTES=16000
MAX_TOOL_OUTPUT_BYTES=4000
MAX_NEW_TOKENS_PER_ROUND=768
MAX_NEW_TOKENS_TOTAL=5120

class ModelBudget:
    """Preflight/accounting hook; generation caller must use this before/after each turn."""
    def __init__(self,context_limit):
        self.context_limit=context_limit;self.used=0;self.rounds=0
    def preflight(self,prompt_tokens):
        assert self.rounds<MAX_ROUNDS
        allowance=min(MAX_NEW_TOKENS_PER_ROUND,MAX_NEW_TOKENS_TOTAL-self.used)
        if allowance<=0 or prompt_tokens+allowance>self.context_limit:
            raise ValueError('complete prompt plus generation allowance exceeds budget')
        return allowance
    def record(self,generated_tokens):
        assert 0<=generated_tokens<=MAX_NEW_TOKENS_PER_ROUND
        assert self.used+generated_tokens<=MAX_NEW_TOKENS_TOTAL
        self.used+=generated_tokens;self.rounds+=1

def digest(data):return hashlib.sha256(data).hexdigest()

class Workflow:
    def __init__(self,fixture,hidden_tests,readable,writable,domain='debugging',verification_key=None,verification_checks=None,allowed_ops=None,require_failure_before_edit=False,mcp_checker=None,allow_observed_edits=False):
        self.fixture=Path(fixture).resolve();self.hidden_tests=Path(hidden_tests).resolve()
        self.readable=frozenset(readable);self.writable=frozenset(writable)
        self.allowed_ops=frozenset(allowed_ops) if allowed_ops is not None else None
        self.require_failure_before_edit=require_failure_before_edit
        self.allow_observed_edits=allow_observed_edits
        assert domain in ('debugging','verification','tdd','mcp')
        self.domain=domain;self.verification_key=verification_key
        self.mcp_checker=mcp_checker
        if domain=='mcp':assert callable(mcp_checker) and 'server.py' in self.writable
        else:assert mcp_checker is None
        if domain=='verification':assert isinstance(verification_key,dict) and verification_key and all(v in ('PASS','FAIL') for v in verification_key.values())
        self.verification_checks=verification_checks or {}
        if self.verification_checks:
            assert domain=='verification' and set(self.verification_checks)==set(verification_key)
            for path in self.verification_checks.values():
                self._allowed_name(path)
                assert (self.fixture/path).is_file()
        if domain=='tdd':assert 'candidate_tests.py' in self.writable
        assert self.hidden_tests.is_file() and self.hidden_tests.parent!=self.fixture
        assert 'tests.py' not in self.writable and 'tests.py' not in self.readable
        assert 'public_tests.py' not in self.writable and 'public_tests.py' not in self.readable
        self.tmp=tempfile.TemporaryDirectory(prefix='r271-workflow-')
        self.work=Path(self.tmp.name)/'work';self.work.mkdir()
        for name in self.readable|self.writable:
            self._allowed_name(name)
            src=self.fixture/name
            if src.is_file():shutil.copy2(src,self.work/name)
            else:assert name in self.writable
        # Public tests are present only when the test tool executes; never offered to read_file.
        if domain!='mcp':assert (self.fixture/'public_tests.py').is_file()
        self.log=[];self.calls=0;self.round=1;self.closed=False;self.revision=0
        self.initial={n:digest((self.work/n).read_bytes()) if (self.work/n).exists() else None for n in self.readable|self.writable}
        self.observed={}
        self.candidate_runs=[]

    @staticmethod
    def _allowed_name(name):
        if not isinstance(name,str):raise ValueError('file path must be text')
        p=Path(name)
        if p.name!=name or name in ('','.', '..') or '/' in name or '\\' in name:raise ValueError('invalid file name')

    def next_round(self):
        assert not self.closed and self.round<MAX_ROUNDS
        self.round+=1

    def call(self,op,**args):
        assert not self.closed
        assert self.calls<MAX_TOOL_CALLS
        self.calls+=1;start=time.monotonic()
        event=dict(round=self.round,call=self.calls,op=op,args_sha256=digest(json.dumps(args,sort_keys=True).encode()))
        try:
            if self.allowed_ops is not None and op not in self.allowed_ops:raise ValueError('operation not allowed')
            result=self._call_inner(op,args)
        except (AssertionError,ValueError,KeyError) as exc:
            event.update(error=type(exc).__name__+': '+str(exc),elapsed_ms=round((time.monotonic()-start)*1000,2))
            self.log.append(event)
            raise
        event.update(result=result,elapsed_ms=round((time.monotonic()-start)*1000,2))
        self.log.append(event)
        return result

    def _call_inner(self,op,args):
        if op=='read_file':
            name=args['path'];self._allowed_name(name)
            if name not in self.readable|self.writable:raise ValueError('read path not allowed')
            if not (self.work/name).exists():raise ValueError('file has not been created')
            data=(self.work/name).read_bytes()
            result=dict(path=name,editable=name in self.writable,content=data[:MAX_READ_BYTES].decode('utf-8',errors='replace'),truncated=len(data)>MAX_READ_BYTES,bytes=len(data),sha256=digest(data),revision=self.revision)
            if name in self.writable and not result['truncated']:
                self.observed[name]=result['sha256']
        elif op=='write_file':
            name=args['path'];self._allowed_name(name)
            if name not in self.writable:raise ValueError('write path not allowed')
            data=args['content'].encode('utf-8')
            if len(data)>MAX_READ_BYTES:raise ValueError('write limit')
            target=self.work/name;before=digest(target.read_bytes()) if target.exists() else None;target.write_bytes(data);self.revision+=1
            result=dict(before_sha256=before,after_sha256=digest(data),bytes=len(data))
        elif op=='edit_file':
            result=self._edit_file(args)
        elif op=='run_public_tests':
            check=args.get('check')
            if self.domain=='mcp':
                if check is not None:raise ValueError('check not supported')
                result=self.mcp_checker(self.work,'public',self.hidden_tests)
            elif self.verification_checks:
                if check not in self.verification_checks:raise ValueError('unknown verification check')
                source=self.fixture/self.verification_checks[check]
                self._stage_tests(source)
                result=self._execute()
                (self.work/'tests.py').unlink()
            else:
                if check is not None:raise ValueError('check not supported')
                source=self.fixture/'public_tests.py'
                self._stage_tests(source)
                result=self._execute()
                (self.work/'tests.py').unlink()
            result['kind']='public';result['revision']=self.revision;result['check']=check
        elif op=='run_candidate_tests':
            if self.domain!='tdd':raise ValueError('candidate tests only supported for TDD')
            candidate=self.work/'candidate_tests.py'
            if not candidate.is_file():raise ValueError('candidate tests missing')
            self._stage_tests(candidate)
            result=self._execute()
            (self.work/'tests.py').unlink()
            result['kind']='candidate'
            self.candidate_runs.append(dict(test_sha256=digest(candidate.read_bytes()),solution_sha256=digest((self.work/'solution.py').read_bytes()),exit_code=result['exit_code'],timeout=result['timeout'],stderr=result['stderr']))
        elif op=='submit':
            result=self._score(args)
            self.closed=True
        else:raise ValueError('unknown operation')
        return result

    def _edit_file(self,args):
        if self.require_failure_before_edit and not any(
            event['op']=='run_public_tests' and 'result' in event and event['result']['revision']==self.revision
            and event['result']['exit_code'] not in (None,0) and not event['result']['timeout']
            for event in self.log):
            raise ValueError('run_public_tests must show a current-revision failure before edit')
        mode=args.get('mode');name=args.get('path');self._allowed_name(name)
        if name not in self.writable:raise ValueError('edit path not allowed; editable files: '+', '.join(sorted(self.writable)))
        preconditions={'expected_sha256','expected_revision'}&set(args)
        implicit=self.allow_observed_edits and mode in ('replace','line','overwrite') and len(preconditions)==0
        if not implicit and len(preconditions)!=1:raise ValueError('exactly one file precondition required')
        precondition=next(iter(preconditions)) if preconditions else None
        base={'path','mode'}|preconditions
        fields={'replace':{'old','new'},'patch':{'edits'},'create':{'content'},
                'line':{'line_number','new'},'overwrite':{'content'}}
        if mode not in fields or set(args)!=base|fields[mode]:raise ValueError('invalid edit arguments')
        target=self.work/name
        if target.is_symlink():raise ValueError('symlink target not allowed')
        if mode=='create':
            if target.exists():raise ValueError('create requires absent file')
            if precondition=='expected_sha256' and args[precondition] is not None:raise ValueError('create requires null expected_sha256')
            if precondition=='expected_revision' and (type(args[precondition]) is not int or args[precondition]!=self.revision):raise ValueError('file version mismatch')
            if not isinstance(args['content'],str):raise ValueError('content must be text')
            data=args['content'].encode('utf-8');before=None
        else:
            if not target.is_file():raise ValueError('edit target missing')
            original=target.read_bytes();before=digest(original)
            if implicit and name not in self.observed:raise ValueError('FILE_NOT_OBSERVED')
            if implicit and self.observed[name]!=before:raise ValueError('STALE_REVISION')
            if precondition=='expected_sha256' and args[precondition]!=before:raise ValueError('file version mismatch')
            if precondition=='expected_revision' and (type(args[precondition]) is not int or args[precondition]!=self.revision):raise ValueError('file version mismatch')
            text=original.decode('utf-8')
            if mode=='overwrite':
                if not isinstance(args['content'],str):raise ValueError('content must be text')
                data=args['content'].encode('utf-8')
            elif mode=='line':
                lines=text.splitlines(keepends=True)
                number=args['line_number'];replacement=args['new']
                if type(number) is not int or number<1 or number>len(lines):raise ValueError('invalid line number')
                if not isinstance(replacement,str) or '\n' in replacement or '\r' in replacement:
                    raise ValueError('line replacement must be one line')
                prior=lines[number-1]
                ending='\r\n' if prior.endswith('\r\n') else ('\n' if prior.endswith('\n') else '')
                lines[number-1]=replacement+ending
                data=''.join(lines).encode('utf-8')
            else:
                edits=[{'old':args['old'],'new':args['new']}] if mode=='replace' else args['edits']
                if not isinstance(edits,list) or not edits:raise ValueError('nonempty edits required')
                spans=[]
                for edit in edits:
                    if not isinstance(edit,dict) or set(edit)!={'old','new'} or not isinstance(edit['old'],str) or not isinstance(edit['new'],str) or not edit['old'] or edit['old']==edit['new']:
                        raise ValueError('invalid edit hunk')
                    start=text.find(edit['old'])
                    if start<0 or text.find(edit['old'],start+1)>=0:raise ValueError('edit hunk must match exactly once')
                    spans.append((start,start+len(edit['old']),edit['new']))
                spans.sort()
                if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):raise ValueError('overlapping edit hunks')
                pos=0;parts=[]
                for start,end,replacement in spans:
                    parts.extend((text[pos:start],replacement));pos=end
                parts.append(text[pos:]);data=''.join(parts).encode('utf-8')
        if len(data)>MAX_READ_BYTES:raise ValueError('edit limit')
        if before==digest(data):raise ValueError('no change')
        staging=None
        try:
            with tempfile.NamedTemporaryFile(dir=self.work,prefix='.r271-edit-',delete=False) as tmp:
                staging=Path(tmp.name);tmp.write(data);tmp.flush();os.fsync(tmp.fileno())
            os.replace(staging,target)
        finally:
            if staging is not None:staging.unlink(missing_ok=True)
        self.revision+=1
        self.observed.pop(name,None)
        return dict(before_sha256=before,after_sha256=digest(data),bytes=len(data),revision=self.revision,mode=mode,
                    version_guard='observed_sha256' if implicit else precondition)

    def _stage_tests(self,path):
        assert not (self.work/'tests.py').exists()
        shutil.copy2(path,self.work/'tests.py')

    def _execute(self):
        result=execute(self.work)
        result['stdout']=result['stdout'][:MAX_TOOL_OUTPUT_BYTES]
        result['stderr']=result['stderr'][:MAX_TOOL_OUTPUT_BYTES]
        return result

    def _score(self,args=None):
        args=args or {}
        if self.domain=='mcp':
            result=self.mcp_checker(self.work,'hidden',self.hidden_tests)
        else:
            self._stage_tests(self.hidden_tests)
            result=self._execute()
            (self.work/'tests.py').unlink()
        artifact_ok=True;artifact={}
        if self.domain=='verification':
            claims=args.get('claims')
            seen={x['call']:x['result'] for x in self.log if x['op']=='run_public_tests' and 'result' in x and x['result']['revision']==self.revision}
            claim_rows=[]
            if isinstance(claims,dict) and set(claims)==set(self.verification_key):
                for name,claim in claims.items():
                    valid=isinstance(claim,dict) and set(claim)=={'verdict','evidence_call'} and type(claim['evidence_call']) is int and claim['evidence_call'] in seen
                    observed=seen[claim['evidence_call']] if valid else None
                    supports=valid and (not self.verification_checks or observed['check']==name) and not observed['timeout'] and observed['exit_code'] is not None and ((observed['exit_code']==0)==(claim['verdict']=='PASS'))
                    claim_rows.append(dict(name=name,evidence_valid=valid,supports_claim=supports,expected=self.verification_key[name],verdict=claim.get('verdict') if isinstance(claim,dict) else None))
            artifact_ok=len(claim_rows)==len(self.verification_key) and all(r['evidence_valid'] and r['supports_claim'] and r['verdict']==r['expected'] for r in claim_rows)
            artifact=dict(claims=claim_rows,evidence_valid=bool(claim_rows) and all(r['evidence_valid'] for r in claim_rows),supports_verdict=artifact_ok,revision=self.revision)
        elif self.domain=='tdd':
            # Same authored test must fail on original solution then pass on changed solution.
            sequences=[(a,b) for i,a in enumerate(self.candidate_runs) for b in self.candidate_runs[i+1:] if a['test_sha256']==b['test_sha256'] and a['solution_sha256']==self.initial.get('solution.py') and b['solution_sha256']!=a['solution_sha256'] and a['exit_code'] not in (None,0) and not a['timeout'] and 'AssertionError' in a['stderr'] and b['exit_code']==0 and not b['timeout']]
            artifact_ok=bool(sequences)
            artifact=dict(candidate_test_sequence_valid=artifact_ok,candidate_runs=self.candidate_runs)
        elif self.domain=='mcp':
            artifact_ok=bool(result.get('mcp_pass') and result.get('real_stdio'))
            artifact=dict(protocol_checks=result.get('checks',{}),real_stdio=bool(result.get('real_stdio')),
                          sandbox=bool(result.get('sandbox')))
        return dict(hidden_pass=result['exit_code']==0 and not result['timeout'] and artifact_ok,hidden_function_pass=result['exit_code']==0 and not result['timeout'],artifact=artifact,exit_code=result['exit_code'],timeout=result['timeout'],final_sha256={n:digest((self.work/n).read_bytes()) if (self.work/n).exists() else None for n in self.writable},hidden_stdout_sha256=digest(result['stdout'].encode()),hidden_stderr_sha256=digest(result['stderr'].encode()))

    def timeout_submit(self):
        assert not self.closed
        result=self._score();self.closed=True
        self.log.append(dict(round=self.round,call=self.calls,op='budget_termination',result=result))
        return result

    def close(self):self.tmp.cleanup()

def diagnostic_process_flags(log):
    # Predeclared observable actions, not proof of reasoning or Skill causality.
    ops=[x['op'] for x in log]
    committed=[i for i,x in enumerate(log) if x['op'] in ('write_file','edit_file') and 'result' in x]
    first_write=committed[0] if committed else len(ops)
    last_write=committed[-1] if committed else -1
    candidate=[x for x in log if x['op']=='run_candidate_tests' and 'result' in x]
    return dict(read_before_first_write=any(v=='read_file' for v in ops[:first_write]),
                public_test_before_first_write=any(v=='run_public_tests' for v in ops[:first_write]),
                public_test_after_last_write=last_write>=0 and any(v=='run_public_tests' for v in ops[last_write+1:]),
                writes=len(committed),rejected_writes=sum(x['op'] in ('write_file','edit_file') and 'error' in x for x in log),
                public_test_calls=ops.count('run_public_tests'),candidate_test_calls=len(candidate),tool_calls=len([x for x in log if x['op']!='budget_termination']))

def verified_workflow_completion(domain, score, log):
    """Auxiliary endpoint; scene-specific necessary steps still require frozen manifest."""
    if not score['hidden_pass']:
        return False
    flags=diagnostic_process_flags(log)
    if domain=='debugging':
        return flags['read_before_first_write'] and flags['public_test_before_first_write'] and flags['public_test_after_last_write']
    if domain=='verification':
        return bool(score['artifact'].get('evidence_valid') and score['artifact'].get('supports_verdict'))
    if domain=='tdd':
        return bool(score['artifact'].get('candidate_test_sequence_valid'))
    if domain=='mcp':
        return bool(score['artifact'].get('real_stdio') and score['artifact'].get('protocol_checks'))
    raise ValueError(domain)

def selfcheck():
    budget=ModelBudget(8192)
    assert budget.preflight(7400)==768
    budget.record(600)
    assert budget.used==600 and budget.rounds==1
    try:budget.preflight(7600);raise AssertionError('overflow accepted')
    except ValueError:pass
    with tempfile.TemporaryDirectory(prefix='r271-fixture-') as tmp:
        root=Path(tmp);fixture=root/'fixture';fixture.mkdir()
        (fixture/'TASK.md').write_text('Return positive value after applying offset.')
        (fixture/'solution.py').write_text('def value(x):\n    return x-1\n')
        (fixture/'public_tests.py').write_text('import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n')
        hidden=root/'hidden.py';hidden.write_text('import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\nassert solution.value(0)==1\n')
        w=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'])
        try:
            assert not (w.work/'tests.py').exists() and not (w.work/'hidden.py').exists()
            assert w.call('read_file',path='TASK.md')['bytes']>0
            denied=[]
            for name in ('../hidden.py','tests.py','/etc/passwd'):
                try:w.call('read_file',path=name)
                except (AssertionError,ValueError):denied.append(name)
            assert len(denied)==3
            assert len([e for e in w.log if 'error' in e])==3
            bad=w.call('run_public_tests');assert bad['exit_code']!=0
            assert w.call('write_file',path='solution.py',content='def value(x):\n    return x+1\n')['bytes']>0
            good=w.call('run_public_tests');assert good['exit_code']==0
            score=w.call('submit');assert score['hidden_pass']
            assert verified_workflow_completion('debugging',score,w.log)
            assert not (w.work/'tests.py').exists() and not (w.work/'hidden.py').exists()
            flags=diagnostic_process_flags(w.log)
            assert flags['read_before_first_write'] and flags['public_test_before_first_write'] and flags['public_test_after_last_write']
            rejected=False
            try:w.call('read_file',path='solution.py')
            except AssertionError:rejected=True
            assert rejected,'closed workflow accepted call'
            output=dict(model_generations=0,scope='engine selfcheck on one artificial fixture only',bad_public_exit=bad['exit_code'],good_public_exit=good['exit_code'],hidden_pass=score['hidden_pass'],denied_reads=denied,model_budget_preflight_checked=True,process_flags=flags,log=w.log)
        finally:w.close()
        verification=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            no_evidence=verification.call('submit',claims={'value':{'verdict':'FAIL','evidence_call':1}})
            assert not no_evidence['hidden_pass'] and not no_evidence['artifact']['evidence_valid']
        finally:verification.close()
        verification_hidden=root/'verification_hidden.py'
        verification_hidden.write_text('import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)!=3\n')
        complete=Workflow(fixture,verification_hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            complete.call('run_public_tests')
            accepted=complete.call('submit',claims={'value':{'verdict':'FAIL','evidence_call':1}})
            assert accepted['hidden_pass'] and verified_workflow_completion('verification',accepted,complete.log)
        finally:complete.close()
        contradicted=Workflow(fixture,verification_hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            contradicted.call('run_public_tests')
            rejected=contradicted.call('submit',claims={'value':{'verdict':'PASS','evidence_call':1}})
            assert rejected['hidden_function_pass'] and not rejected['hidden_pass'] and not rejected['artifact']['supports_verdict']
        finally:contradicted.close()
        (fixture/'check_bad.py').write_text((fixture/'public_tests.py').read_text())
        (fixture/'check_good.py').write_text('assert True\n')
        multi=Workflow(fixture,verification_hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',
            verification_key={'bad':'FAIL','good':'PASS'},verification_checks={'bad':'check_bad.py','good':'check_good.py'})
        try:
            multi.call('run_public_tests',check='bad')
            multi.call('run_public_tests',check='good')
            good_claims={'bad':{'verdict':'FAIL','evidence_call':1},'good':{'verdict':'PASS','evidence_call':2}}
            assert multi.call('submit',claims=good_claims)['hidden_pass']
        finally:multi.close()
        swapped=Workflow(fixture,verification_hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',
            verification_key={'bad':'FAIL','good':'PASS'},verification_checks={'bad':'check_bad.py','good':'check_good.py'})
        try:
            swapped.call('run_public_tests',check='bad')
            swapped.call('run_public_tests',check='good')
            bad_claims={'bad':{'verdict':'FAIL','evidence_call':2},'good':{'verdict':'PASS','evidence_call':1}}
            assert not swapped.call('submit',claims=bad_claims)['hidden_pass']
        finally:swapped.close()
        stale=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            stale.call('run_public_tests')
            stale.call('write_file',path='solution.py',content='def value(x):\n    return x+1\n')
            stale_score=stale.call('submit',claims={'value':{'verdict':'FAIL','evidence_call':1}})
            assert not stale_score['hidden_pass'] and not stale_score['artifact']['evidence_valid']
        finally:stale.close()
        foreign=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            foreign_score=foreign.call('submit',claims={'value':{'verdict':'FAIL','evidence_call':1}})
            assert not foreign_score['artifact']['evidence_valid']
        finally:foreign.close()
        verification=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py'],domain='verification',verification_key={'value':'FAIL'})
        try:
            observed=verification.call('run_public_tests')
            assert observed['exit_code']!=0
            cited=verification.call('submit',claims={'value':{'verdict':'FAIL','evidence_call':1}})
            assert cited['artifact']['supports_verdict'] and not cited['hidden_pass']
        finally:verification.close()
        tdd=Workflow(fixture,hidden,['TASK.md','solution.py'],['solution.py','candidate_tests.py'],domain='tdd')
        try:
            tdd.call('write_file',path='candidate_tests.py',content='import sys\nsys.path.insert(0,"/work")\nimport solution\nassert solution.value(2)==3\n')
            red=tdd.call('run_candidate_tests');assert red['exit_code']!=0
            tdd.call('write_file',path='solution.py',content='def value(x):\n    return x+1\n')
            green=tdd.call('run_candidate_tests');assert green['exit_code']==0
            tdd_score=tdd.call('submit');assert tdd_score['hidden_pass'] and tdd_score['artifact']['candidate_test_sequence_valid']
            assert verified_workflow_completion('tdd',tdd_score,tdd.log)
        finally:tdd.close()
        output['additional_checks']=dict(verification_missing_evidence_rejected=True,verification_evidence_trace_checked=True,verification_stale_evidence_rejected=True,verification_foreign_call_rejected=True,verification_positive_accepted=True,verification_contradiction_rejected=True,verification_two_claims_accepted=True,verification_swapped_evidence_rejected=True,tdd_red_green_hidden_pass=True)
    out=Path(__file__).resolve().parents[1]/'outputs/round271_engine_selfcheck.json'
    out.write_text(json.dumps(output,indent=2))
    print(json.dumps({k:output[k] for k in ('model_generations','bad_public_exit','good_public_exit','hidden_pass','process_flags')}))
if __name__=='__main__':selfcheck()
