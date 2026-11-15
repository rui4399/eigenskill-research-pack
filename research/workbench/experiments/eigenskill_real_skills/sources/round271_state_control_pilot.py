"""R271 development pilot: Format vs Full Skill vs generic state guidance.

This is deliberately not a confirmation experiment.  It uses eight author
development fixtures, the same Qwen model and shared workflow budgets, and
keeps the executor's edit-before-test rule disabled.  The third condition is
named GenericStateControl: it is a controller baseline, not ESA.
"""
import hashlib
import json
import re
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_model_loop import run_instance
from round271_qwen_smoke import MODEL, ROOT
from round271_workflow_engine import (MAX_NEW_TOKENS_PER_ROUND,
                                      MAX_NEW_TOKENS_TOTAL, MAX_ROUNDS,
                                      MAX_TOOL_CALLS, ModelBudget,
                                      diagnostic_process_flags, digest,
                                      verified_workflow_completion,
                                      Workflow)
from round271_native_tools import QwenCalibratedBackend


IDS = ('R271-04', 'R271-05', 'R271-09', 'R271-10',
       'R271-17', 'R271-18', 'R271-25', 'R271-26')
DATA = ROOT / 'data/round271_development_projects'
HIDDEN = ROOT / 'data/round271_hidden_checks'
OUTPUT = ROOT / 'outputs/round271_state_control_pilot_v1.json'

SKILLS = {
    'debugging': ROOT / 'data/cross_family_skill_snapshots/systematic-debugging/SKILL.md',
    'verification': ROOT / 'data/cross_family_skill_snapshots/verification-before-completion/SKILL.md',
    'tdd': Path('/home/rui/.codex/skills/test-driven-development/SKILL.md'),
    'mcp': ROOT / 'data/cross_family_skill_snapshots/mcp-builder/SKILL.md',
}


def read_text(path):
    return Path(path).read_text(encoding='utf-8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def function(name, description, properties=None, required=()):
    properties = properties or {}
    schema = {'type': 'object', 'properties': properties,
              'additionalProperties': False}
    if required:
        schema['required'] = list(required)
    return {'type': 'function', 'function': {
        'name': name, 'description': description, 'parameters': schema}}


def tool_set(domain):
    tools = [function('read_file', 'Read an allowed project file and return its text, SHA256 and revision.',
                       {'path': {'type': 'string'}}, ('path',))]
    if domain == 'verification':
        tools.append(function('run_public_tests', 'Run one named current verification check.',
                               {'check': {'type': 'string'}}, ('check',)))
    elif domain == 'tdd':
        tools.append(function('run_public_tests', 'Run the current public tests.', {}, ()))
        tools.append(function('run_candidate_tests', 'Run the candidate_tests.py file you created.', {}, ()))
    else:
        tools.append(function('run_public_tests', 'Run the current public tests or MCP checks.', {}, ()))
    if domain == 'tdd':
        tools.append(function('write_file', 'Create or replace an allowed candidate test file.',
                               {'path': {'type': 'string'}, 'content': {'type': 'string'}},
                               ('path', 'content')))
    tools.append(function('edit_content',
                           'Replace the complete content of an editable file that you have read. '
                           'The executor checks the observed version and writes atomically.',
                           {'path': {'type': 'string'}, 'content': {'type': 'string'}},
                           ('path', 'content')))
    if domain == 'verification':
        tools.append(function('submit', 'Submit one verdict and matching evidence call for each check.',
                               {'claims': {'type': 'object'}}, ('claims',)))
    else:
        tools.append(function('submit', 'Submit the current workspace for hidden acceptance.', {}, ()))
    return tools


CALL = re.compile(r'\s*<tool_call>\s*<function=([a-z_]+)>\s*(.*?)\s*</function>\s*</tool_call>\s*', re.S)
PARAM = re.compile(r'<parameter=([a-z_]+)>\n(.*?)\n</parameter>', re.S)


def parse_action(raw, domain):
    match = CALL.fullmatch(raw)
    if not match:
        raise ValueError('expected exactly one complete Qwen tool call')
    op, body = match.groups()
    args = {}
    pos = 0
    json_fields = {'claims'}
    for field in PARAM.finditer(body):
        if body[pos:field.start()].strip():
            raise ValueError('unexpected content in tool call')
        name, value = field.groups()
        if name in args or any(marker in value for marker in
                                ('<parameter=', '</parameter>', '<tool_call>', '</tool_call>')):
            raise ValueError('duplicate or nested parameter')
        if name in json_fields:
            try:
                value = json.loads(value)
            except json.JSONDecodeError as exc:
                raise ValueError('invalid JSON parameter') from exc
        args[name] = value
        pos = field.end()
    if body[pos:].strip():
        raise ValueError('unexpected trailing content')
    expected = {
        'read_file': {'path'}, 'run_public_tests': set(),
        'run_candidate_tests': set(), 'write_file': {'path', 'content'},
        'edit_content': {'path', 'content'}, 'submit': set(),
    }
    if domain == 'verification':
        expected['run_public_tests'] = {'check'}
        expected['submit'] = {'claims'}
    allowed = set(expected)
    if op not in allowed or set(args) != expected[op]:
        raise ValueError('unexpected tool parameters')
    if op == 'edit_content':
        args['mode'] = 'overwrite'
        op = 'edit_file'
    return {'op': op, 'args': args}


def make_workflow(case):
    fixture = DATA / case
    hidden = HIDDEN / case / ('manifest.json' if case in ('R271-25', 'R271-26') else 'tests.py')
    if case in ('R271-09', 'R271-10'):
        key = {'status': 'FAIL'} if case == 'R271-09' else {'ingest': 'PASS', 'export': 'FAIL'}
        checks = {'status': 'public_tests.py'} if case == 'R271-09' else {
            'ingest': 'check_ingest.py', 'export': 'check_export.py'}
        return Workflow(fixture, hidden, ['TASK.md', 'solution.py'], [],
                        domain='verification', verification_key=key,
                        verification_checks=checks,
                        allowed_ops={'read_file', 'run_public_tests', 'submit'})
    if case in ('R271-17', 'R271-18'):
        return Workflow(fixture, hidden, ['TASK.md', 'solution.py'],
                        ['solution.py', 'candidate_tests.py'], domain='tdd',
                        allowed_ops={'read_file', 'run_public_tests', 'run_candidate_tests',
                                     'write_file', 'edit_file', 'submit'},
                        allow_observed_edits=True)
    if case in ('R271-25', 'R271-26'):
        return Workflow(fixture, hidden, ['TASK.md', 'server.py'], ['server.py'],
                        domain='mcp', mcp_checker=check_mcp,
                        allowed_ops={'read_file', 'run_public_tests', 'edit_file', 'submit'},
                        allow_observed_edits=True)
    return Workflow(fixture, hidden, ['TASK.md', 'solution.py'], ['solution.py'],
                    domain='debugging',
                    allowed_ops={'read_file', 'run_public_tests', 'edit_file', 'submit'},
                    allow_observed_edits=True)


def initial_prompt(domain, condition, skill_text=''):
    base = ('Use exactly one complete function call per turn and no Markdown outside the call. '
            'Read TASK.md and the allowed source files. Use the available tools, preserve the task '
            'constraints, and submit only after you have done the required checks. Hidden checks are unavailable.')
    if domain == 'verification':
        base += ' For verification, run every named check and submit a separate claim with the matching evidence call.'
    elif domain == 'tdd':
        base += ' For TDD, create candidate_tests.py, observe it fail, then edit the implementation and rerun the same test.'
    elif domain == 'mcp':
        base += ' For MCP, use the real public checks and submit a service that passes the protocol checks.'
    else:
        base += ' For debugging, inspect the source and public failure, make a minimal edit, reread, retest, and submit.'
    if condition == 'FullSkill':
        base += '\n\nFULL SKILL DOCUMENT:\n' + skill_text
    elif condition == 'GenericStateControl':
        base += '\n\nSTATE GUIDANCE:\n' + state_guidance(domain, [])
    return base


def successful_ops(log):
    return [row['op'] for row in log if 'result' in row]


def state_guidance(domain, log):
    ops = successful_ops(log)
    if domain == 'verification':
        if 'submit' not in ops:
            return 'Run each named current check, then submit one evidence-backed verdict per check.'
    if domain == 'tdd':
        if 'write_file' not in ops:
            return 'Create candidate_tests.py with a focused failing assertion before editing the implementation.'
        if 'run_candidate_tests' not in ops:
            return 'Run the candidate test now and inspect the failure before editing the implementation.'
        if 'edit_file' not in ops:
            return 'Use the observed failure to edit the implementation, then rerun the same candidate test.'
        if ops.count('run_candidate_tests') < 2:
            return 'The implementation was edited. Rerun the unchanged candidate test before public tests and submit.'
    if 'read_file' not in ops:
        return 'Read TASK.md and the editable source before making a change.'
    if 'run_public_tests' not in ops:
        return 'Run the public check now to collect current evidence before editing.'
    if 'edit_file' in ops and ops.index('edit_file') > ops.index('run_public_tests'):
        if ops.count('run_public_tests') < 2:
            return 'A file was edited. Reread the new revision and rerun the public check before submitting.'
        return 'The current checks have been rerun. Submit the verified workspace.'
    return 'Use the observed failure to make one minimal edit, then reread and rerun the checks.'


class PilotBackend(QwenCalibratedBackend):
    parse_action = staticmethod(parse_action)

    def __init__(self, tools, domain):
        self.pilot_tools = tools
        self.pilot_domain = domain
        super().__init__()

    def _encode(self, messages):
        return self.tokenizer.apply_chat_template(messages, tools=self.pilot_tools,
                                                   tokenize=True, add_generation_prompt=True,
                                                   enable_thinking=False, return_tensors='pt')

    def parse_action(self, raw):
        return parse_action(raw, self.pilot_domain)


def run_conditioned(workflow, backend, messages, context_limit, condition):
    budget = ModelBudget(context_limit)
    messages = list(messages)
    trace = []
    termination = None
    score = None
    while not workflow.closed:
        if budget.rounds or workflow.calls >= MAX_TOOL_CALLS:
            if budget.rounds >= MAX_ROUNDS or workflow.calls >= MAX_TOOL_CALLS:
                termination = 'budget'
                score = workflow.timeout_submit()
                break
            workflow.next_round()
        serialized = json.dumps(messages, ensure_ascii=False, sort_keys=True)
        try:
            prompt_tokens = backend.count(messages)
            allowance = budget.preflight(prompt_tokens)
        except (AssertionError, ValueError, RuntimeError) as exc:
            trace.append({'prompt_sha256': digest(serialized.encode()), 'error': repr(exc)})
            termination = 'context_or_token_budget'
            score = workflow.timeout_submit()
            break
        try:
            raw, generated = backend.generate(messages, allowance)
            budget.record(generated)
        except Exception as exc:
            trace.append({'prompt_sha256': digest(serialized.encode()), 'error': repr(exc)})
            termination = 'backend_error'
            score = workflow.timeout_submit()
            break
        entry = {'prompt_sha256': digest(serialized.encode()), 'prompt_tokens': prompt_tokens,
                 'allowance': allowance, 'raw_output': raw, 'generated_tokens': generated}
        trace.append(entry)
        messages.append({'role': 'assistant', 'content': raw})
        try:
            action = backend.parse_action(raw)
            entry['parsed_action'] = action
            result = workflow.call(action['op'], **action['args'])
            messages.append({'role': 'tool', 'content': json.dumps(result, ensure_ascii=False, sort_keys=True)})
            if condition == 'GenericStateControl' and action['op'] != 'submit':
                messages.append({'role': 'user', 'content': '[STATE GUIDANCE]\n' + state_guidance(workflow.domain, workflow.log)})
            if action['op'] == 'submit':
                termination = 'submit'
                score = result
        except (ValueError, KeyError, AssertionError, TypeError) as exc:
            entry['action_error'] = {'error': type(exc).__name__ + ': ' + str(exc)}
            messages.append({'role': 'tool', 'content': json.dumps(entry['action_error'])})
            if condition == 'GenericStateControl':
                messages.append({'role': 'user', 'content': '[STATE GUIDANCE]\n' + state_guidance(workflow.domain, workflow.log)})
    return {'termination': termination, 'score': score,
            'vwc': verified_workflow_completion(workflow.domain, score, workflow.log),
            'process': diagnostic_process_flags(workflow.log),
            'generated_tokens': budget.used, 'decisions': budget.rounds,
            'tool_log': workflow.log, 'model_trace': trace,
            'final_messages': messages,
            'final_snapshot': {name: (workflow.work / name).read_text(encoding='utf-8')
                               if (workflow.work / name).exists() else None
                               for name in sorted(workflow.readable | workflow.writable)}}


def replay(case, result, condition, domain):
    workflow = make_workflow(case)
    try:
        for entry in result['model_trace']:
            try:
                action = parse_action(entry['raw_output'], domain)
                workflow.call(action['op'], **action['args'])
            except (ValueError, KeyError, AssertionError, TypeError):
                pass
            if workflow.closed:
                break
        score = workflow.log[-1]['result'] if workflow.closed else workflow.timeout_submit()
        snapshot = {name: (workflow.work / name).read_text(encoding='utf-8')
                    if (workflow.work / name).exists() else None
                    for name in sorted(workflow.readable | workflow.writable)}
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code', 'final_sha256',
                'hidden_stdout_sha256', 'hidden_stderr_sha256')
        return {'score_match': all(score.get(k) == result['score'].get(k) for k in keys),
                'snapshot_match': snapshot == result['final_snapshot'],
                'accepted_edits': sum(row['op'] in ('edit_file', 'write_file') and 'result' in row
                                      for row in workflow.log)}
    finally:
        workflow.close()


def run_one(case, condition, backend, skill_text, domain):
    workflow = make_workflow(case)
    try:
        system = initial_prompt(domain, condition, skill_text)
        result = run_conditioned(workflow, backend,
                                 [{'role': 'system', 'content': system},
                                  {'role': 'user', 'content': 'Work on TASK.md in the isolated project.'}],
                                 32768, condition)
    finally:
        workflow.close()
    result.update(case=case, domain=domain, condition=condition,
                  model='Qwen3.5-0.8B', model_path=MODEL, precision='BF16',
                  protocol='r271-state-control-pilot-v1',
                  tool_budget={'rounds': MAX_ROUNDS, 'calls': MAX_TOOL_CALLS,
                               'new_tokens_per_round': MAX_NEW_TOKENS_PER_ROUND,
                               'new_tokens_total': MAX_NEW_TOKENS_TOTAL},
                  skill_sha256=sha(SKILLS[domain]) if condition == 'FullSkill' else None,
                  system_sha256=hashlib.sha256(system.encode()).hexdigest(),
                  tools_sha256=hashlib.sha256(json.dumps(backend.pilot_tools, sort_keys=True).encode()).hexdigest())
    result['replay'] = replay(case, result, condition, domain)
    assert result['replay']['score_match'] and result['replay']['snapshot_match']
    return result


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    domains = {'R271-04': 'debugging', 'R271-05': 'debugging',
               'R271-09': 'verification', 'R271-10': 'verification',
               'R271-17': 'tdd', 'R271-18': 'tdd',
               'R271-25': 'mcp', 'R271-26': 'mcp'}
    all_results = []
    for condition in ('Format', 'FullSkill', 'GenericStateControl'):
        # Load the model once per condition. Tool declarations are changed only
        # before each fresh isolated domain run; no model state is shared.
        backend = PilotBackend(tool_set('debugging'), 'debugging')
        for domain in ('debugging', 'verification', 'tdd', 'mcp'):
            backend.pilot_tools = tool_set(domain)
            backend.pilot_domain = domain
            skill_text = read_text(SKILLS[domain]) if condition == 'FullSkill' else ''
            for case in IDS:
                if domains[case] != domain:
                    continue
                print(json.dumps({'starting': case, 'condition': condition}), flush=True)
                all_results.append(run_one(case, condition, backend, skill_text, domain))
        del backend
    report = {
        'evidence_level': 'development pilot on eight author fixtures; no independent semantic review',
        'purpose': 'workflow reachability and generic state-control diagnosis; not confirmation',
        'conditions': ['Format', 'FullSkill', 'GenericStateControl'],
        'scenario_ids': list(IDS), 'scenario_count': len(IDS),
        'run_count': len(all_results), 'model_generations_on_new_scenarios': len(all_results),
        'human_scenario_reviews': 0, 'human_skill_relation_reviews': 0,
        'results': all_results,
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    summary = {}
    for condition in report['conditions']:
        rows = [r for r in all_results if r['condition'] == condition]
        summary[condition] = {
            'hidden_pass': sum(r['score']['hidden_pass'] for r in rows),
            'vwc': sum(r['vwc'] for r in rows),
            'accepted_edits': sum(r['replay']['accepted_edits'] for r in rows),
            'runs': len(rows),
        }
    print(json.dumps({'summary': summary}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
