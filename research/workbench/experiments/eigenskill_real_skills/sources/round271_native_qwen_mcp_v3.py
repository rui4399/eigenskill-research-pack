"""One frozen minimal replace_text protocol trial on an old MCP development fixture."""
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_model_loop import run_instance
from round271_native_tools import QwenCalibratedBackend, parse_calibrated_action
from round271_native_qwen_mcp_v2 import fixture
from round271_qwen_smoke import MODEL, ROOT
from round271_workflow_engine import Workflow, digest

TOOLS = [
    {'type': 'function', 'function': {'name': 'read_file',
        'description': 'Read TASK.md or server.py, including its current revision.',
        'parameters': {'type': 'object', 'properties': {'path': {'type': 'string'}},
            'required': ['path'], 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'run_public_tests',
        'description': 'Run real public MCP checks on the current server.py.',
        'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'replace_text',
        'description': 'Replace one short exact text snippet in server.py. The tool checks the revision and writes atomically.',
        'parameters': {'type': 'object', 'properties': {
            'path': {'type': 'string'}, 'expected_revision': {'type': 'integer'},
            'old': {'type': 'string'}, 'new': {'type': 'string'}},
            'required': ['path', 'expected_revision', 'old', 'new'], 'additionalProperties': False}}},
    {'type': 'function', 'function': {'name': 'submit',
        'description': 'Submit the current project for independent hidden MCP checks.',
        'parameters': {'type': 'object', 'properties': {}, 'additionalProperties': False}}},
]

SYSTEM = ('Use one complete function call per turn. Do not write a plan or explanation. '
          'Read TASK.md and server.py, run_public_tests, then use replace_text to change only a short exact '
          'snippet in server.py. Its fields are path, expected_revision, old, new. '
          'Read current revision from the tool response. Retest and submit. '
          'Do not output code outside a tool call. Do not request hidden tests.')


def parse_v3(raw):
    if '<function=replace_text>' in raw:
        if raw.count('<function=replace_text>') != 1:
            raise ValueError('multiple replace_text calls')
        raw = raw.replace('<function=replace_text>', '<function=edit_replace>')
    result = parse_calibrated_action(raw)
    if result['op'] not in {'read_file', 'run_public_tests', 'edit_file', 'submit'}:
        raise ValueError('operation unavailable in v3')
    if result['op'] == 'edit_file' and result['args'].get('mode') != 'replace':
        raise ValueError('only replace_text is available in v3')
    return result


def make_workflow(project, hidden):
    return Workflow(project, hidden, ['TASK.md', 'server.py'], ['server.py'],
        domain='mcp', mcp_checker=check_mcp,
        allowed_ops={'read_file', 'run_public_tests', 'edit_file', 'submit'},
        require_failure_before_edit=True)


def l0_scripted_check():
    with tempfile.TemporaryDirectory(prefix='r271-mcp-v3-l0-') as folder:
        project, hidden = fixture(Path(folder))
        workflow = make_workflow(project, hidden)
        try:
            before = workflow.call('read_file', path='server.py')
            failed = workflow.call('run_public_tests')
            assert failed['exit_code'] == 1
            old = 'next_cursor = None'
            new = 'next_cursor = cursor + 2 if cursor + 2 < len(records) else None'
            raw = ('<tool_call>\n<function=replace_text>\n'
                '<parameter=path>\nserver.py\n</parameter>\n'
                f'<parameter=expected_revision>\n{before["revision"]}\n</parameter>\n'
                f'<parameter=old>\n{old}\n</parameter>\n'
                f'<parameter=new>\n{new}\n</parameter>\n'
                '</function>\n</tool_call>')
            action = parse_v3(raw)
            edited = workflow.call(action['op'], **action['args'])
            reread = workflow.call('read_file', path='server.py')
            public = workflow.call('run_public_tests')
            hidden_score = workflow.call('submit')
            checks = {
                'parsed_short_edit': action['args']['old'] == old and action['args']['new'] == new,
                'landed': edited['after_sha256'] != before['sha256'] and reread['sha256'] == edited['after_sha256'],
                'persisted': new in reread['content'] and old not in reread['content'],
                'retested_revision': public['revision'] == edited['revision'] and public['exit_code'] == 0,
                'hidden_pass': hidden_score['hidden_pass'],
            }
            assert all(checks.values()), checks
            return {'checks': checks, 'before_sha256': before['sha256'],
                'after_sha256': edited['after_sha256'], 'trace': workflow.log}
        finally:
            workflow.close()


def replay(project, hidden, result):
    workflow = make_workflow(project, hidden)
    try:
        for row in result['model_trace']:
            try:
                action = parse_v3(row['raw_output'])
                workflow.call(action['op'], **action['args'])
            except (ValueError, KeyError, TypeError, AssertionError):
                pass
            if workflow.closed:
                break
        score = workflow.log[-1]['result'] if workflow.closed else workflow.timeout_submit()
        snapshot = {name: (workflow.work / name).read_text() if (workflow.work / name).exists() else None
            for name in sorted(workflow.readable | workflow.writable)}
        return {'score_match': all(score[key] == result['score'][key]
            for key in ('hidden_pass', 'hidden_function_pass', 'exit_code', 'final_sha256')),
            'snapshot_match': snapshot == result['final_snapshot'],
            'accepted_edits': sum(event['op'] == 'edit_file' and 'result' in event for event in workflow.log)}
    finally:
        workflow.close()


def main():
    output = ROOT / 'outputs/round271_native_qwen_mcp_bugfix_v3.json'
    l0_output = ROOT / 'outputs/round271_mcp_minimal_edit_l0_v3.json'
    if output.exists() or l0_output.exists():
        raise FileExistsError('v3 output exists')
    l0 = l0_scripted_check()
    l0_output.write_text(json.dumps({'model_generations': 0, 'scope': 'authored old development fixture', **l0},
        ensure_ascii=False, indent=2) + '\n')

    class Backend(QwenCalibratedBackend):
        parse_action = staticmethod(parse_v3)

        def _encode(self, messages):
            return self.tokenizer.apply_chat_template(messages, tools=TOOLS, tokenize=True,
                add_generation_prompt=True, enable_thinking=False, return_tensors='pt')

    backend = Backend()
    with tempfile.TemporaryDirectory(prefix='r271-mcp-v3-model-') as folder:
        project, hidden = fixture(Path(folder))
        workflow = make_workflow(project, hidden)
        try:
            result = run_instance(workflow, backend,
                [{'role': 'system', 'content': SYSTEM},
                 {'role': 'user', 'content': 'Work on TASK.md in the isolated development project.'}], 32768)
        finally:
            workflow.close()
        result.update(model='Qwen3.5-0.8B', model_path=MODEL, precision='BF16',
            condition='Format', purpose='one adaptive old-fixture minimal-edit calibration, no Skill efficacy',
            scenario='mcp_pagination_bugfix_short_service',
            tools_sha256=digest(json.dumps(TOOLS, sort_keys=True).encode()),
            system_sha256=digest(SYSTEM.encode()),
            initial_sha256={name: digest((project / name).read_bytes()) for name in ('TASK.md', 'server.py')},
            private_manifest_sha256=digest(hidden.read_bytes()),
            l0_sha256=digest(l0_output.read_bytes()), replay=replay(project, hidden, result))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'termination': result['termination'], 'decisions': result['decisions'],
            'accepted_edits': result['replay']['accepted_edits'],
            'hidden_pass': result['score']['hidden_pass'], 'vwc': result['vwc']}))


if __name__ == '__main__':
    main()
