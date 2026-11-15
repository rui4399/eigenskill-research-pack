"""Qwen3.5 native tool declarations and strict single-call parser for R271 engineering."""
import json
import re
from round271_qwen_smoke import QwenBackend

TOOLS=[
    {'type':'function','function':{'name':'read_file','description':'Read an allowed project file and return its text, SHA256 and workspace revision.',
        'parameters':{'type':'object','properties':{'path':{'type':'string','description':'TASK.md or solution.py'}},'required':['path']}}},
    {'type':'function','function':{'name':'run_public_tests','description':'Run the public checks on the current project snapshot.',
        'parameters':{'type':'object','properties':{}}}},
    {'type':'function','function':{'name':'edit_replace','description':'Atomically replace one exact snippet in an editable file. Read that file first and copy its revision.',
        'parameters':{'type':'object','properties':{'path':{'type':'string'},'expected_revision':{'type':'integer'},
            'old':{'type':'string'},'new':{'type':'string'}},'required':['path','expected_revision','old','new'],'additionalProperties':False}}},
    {'type':'function','function':{'name':'edit_patch','description':'Atomically apply several nonoverlapping exact replacements in one editable file.',
        'parameters':{'type':'object','properties':{'path':{'type':'string'},'expected_revision':{'type':'integer'},
            'edits':{'type':'array','items':{'type':'object','properties':{'old':{'type':'string'},'new':{'type':'string'}},'required':['old','new'],'additionalProperties':False}}},
            'required':['path','expected_revision','edits'],'additionalProperties':False}}},
    {'type':'function','function':{'name':'edit_create','description':'Atomically create a new allowed file when it does not yet exist.',
        'parameters':{'type':'object','properties':{'path':{'type':'string'},'expected_revision':{'type':'integer'},
            'content':{'type':'string'}},'required':['path','expected_revision','content'],'additionalProperties':False}}},
    {'type':'function','function':{'name':'submit','description':'Submit the current project snapshot for hidden acceptance.',
        'parameters':{'type':'object','properties':{}}}},
]

CALL=re.compile(r'\s*<tool_call>\s*<function=([a-z_]+)>\s*(.*?)\s*</function>\s*</tool_call>\s*',re.S)
PARAM=re.compile(r'<parameter=([a-z_]+)>\n(.*?)\n</parameter>',re.S)

def parse_action(raw):
    match=CALL.fullmatch(raw)
    if not match:raise ValueError('expected exactly one complete Qwen tool call')
    op,body=match.groups();args={};pos=0
    for field in PARAM.finditer(body):
        if body[pos:field.start()].strip():raise ValueError('unexpected content in tool call')
        name,value=field.groups()
        if name in args:raise ValueError('duplicate tool parameter')
        if '<parameter=' in value or '</parameter>' in value or '<tool_call>' in value or '</tool_call>' in value:
            raise ValueError('nested tool markup in parameter')
        if name in ('expected_revision','edits'):
            value=json.loads(value)
        args[name]=value;pos=field.end()
    if body[pos:].strip():raise ValueError('unexpected trailing content in tool call')
    edit_modes={'edit_replace':'replace','edit_patch':'patch','edit_create':'create'}
    if op in edit_modes:
        args['mode']=edit_modes[op];op='edit_file'
    return dict(op=op,args=args)

def parse_calibrated_action(raw):
    """Accept narration around one call and a consistent redundant revision alias."""
    matches=list(re.finditer(r'<tool_call>.*?</tool_call>',raw,re.S))
    if len(matches)!=1 or raw.count('<tool_call>')!=1 or raw.count('</tool_call>')!=1:
        raise ValueError('expected exactly one complete tool call')
    match=matches[0]
    outside=raw[:match.start()]+raw[match.end():]
    if '<function=' in outside or '<parameter=' in outside:raise ValueError('tool markup outside call')
    body=match.group()
    parsed=CALL.fullmatch(body)
    if not parsed:raise ValueError('invalid tool call wrapper')
    op,parameters=parsed.groups();args={};pos=0
    for field in PARAM.finditer(parameters):
        if parameters[pos:field.start()].strip():raise ValueError('unexpected content in tool call')
        name,value=field.groups()
        if name in args:raise ValueError('duplicate parameter')
        if name in ('expected_revision','old_revision','edits'):
            value=json.loads(value)
        args[name]=value;pos=field.end()
    if parameters[pos:].strip():raise ValueError('trailing tool markup')
    if 'old_revision' in args:
        if op!='edit_replace' or args['old_revision']!=args.get('expected_revision'):
            raise ValueError('conflicting old_revision')
        del args['old_revision']
    expected={'read_file':{'path'},'run_public_tests':set(),'submit':set(),
              'edit_replace':{'path','expected_revision','old','new'},
              'edit_patch':{'path','expected_revision','edits'},
              'edit_create':{'path','expected_revision','content'}}
    if op not in expected or set(args)!=expected[op]:raise ValueError('unexpected tool parameters')
    edit_modes={'edit_replace':'replace','edit_patch':'patch','edit_create':'create'}
    if op in edit_modes:args['mode']=edit_modes[op];op='edit_file'
    return dict(op=op,args=args)

class QwenNativeBackend(QwenBackend):
    def _encode(self,messages):
        return self.tokenizer.apply_chat_template(messages,tools=TOOLS,tokenize=True,
            add_generation_prompt=True,enable_thinking=False,return_tensors='pt')
    parse_action=staticmethod(parse_action)

class QwenNativeBoundaryBackend(QwenNativeBackend):
    def generate(self,messages,allowance):
        from transformers import StoppingCriteria,StoppingCriteriaList
        encoded=self._encode(messages).to('cuda:0')
        tokenizer=self.tokenizer;start=encoded['input_ids'].shape[-1]
        class ToolBoundary(StoppingCriteria):
            stopped=False
            def __call__(self,input_ids,scores,**kwargs):
                tail=tokenizer.decode(input_ids[0,max(start,input_ids.shape[-1]-24):],skip_special_tokens=False)
                self.stopped='</tool_call>' in tail
                return self.stopped
        boundary=ToolBoundary()
        with self.torch.inference_mode():
            output=self.model.generate(**encoded,do_sample=False,max_new_tokens=allowance,
                eos_token_id=self.tokenizer.eos_token_id,pad_token_id=self.tokenizer.eos_token_id,
                stopping_criteria=StoppingCriteriaList([boundary]))
        generated=output[0,start:].tolist()
        self.last_stopped_on_tool_boundary=boundary.stopped
        return tokenizer.decode(generated,skip_special_tokens=True).strip(),len(generated)

class QwenCalibratedBackend(QwenNativeBoundaryBackend):
    parse_action=staticmethod(parse_calibrated_action)

def selfcheck():
    good='<tool_call>\n<function=edit_replace>\n<parameter=path>\nsolution.py\n</parameter>\n<parameter=expected_revision>\n0\n</parameter>\n<parameter=old>\nx-1\n</parameter>\n<parameter=new>\nx+1\n</parameter>\n</function>\n</tool_call>'
    action=parse_action(good)
    assert action['op']=='edit_file' and action['args']==dict(path='solution.py',mode='replace',expected_revision=0,old='x-1',new='x+1')
    for raw in (good+good,good[:-12],good+'text',good.replace('x-1','x-1</parameter>junk')):
        try:parse_action(raw)
        except ValueError:pass
        else:raise AssertionError('invalid native tool call accepted')
    narrated='I will edit.\n'+good.replace('<parameter=expected_revision>\n0\n</parameter>','<parameter=expected_revision>\n0\n</parameter>\n<parameter=old_revision>\n0\n</parameter>')
    assert parse_calibrated_action(narrated)==action
    for invalid in (narrated+good,narrated.replace('<parameter=old_revision>\n0','<parameter=old_revision>\n1'),narrated.replace('<parameter=old_revision>','<parameter=unknown>')):
        try:parse_calibrated_action(invalid)
        except ValueError:pass
        else:raise AssertionError('invalid calibrated call accepted')
    print(json.dumps(dict(parser_cases=9,passed=True)))

if __name__=='__main__':selfcheck()
