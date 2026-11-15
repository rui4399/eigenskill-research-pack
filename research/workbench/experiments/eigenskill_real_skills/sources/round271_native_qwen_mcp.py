"""Format-only Qwen MCP engineering smoke on an old authored pagination fixture."""
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_model_loop import run_instance
from round271_native_tools import QwenCalibratedBackend, TOOLS, parse_calibrated_action
from round271_qwen_smoke import MODEL, ROOT
from round271_workflow_engine import Workflow, digest

SYSTEM = ('Use the available functions to work on TASK.md. Read the task and server.py. '
          'Run the public MCP checks, make a local edit to the editable file, rerun the checks, '
          'then submit. Use one function call per turn. Copy the current workspace revision from a tool result. '
          'The hidden checks are unavailable until submit.')
OPS = {'read_file', 'run_public_tests', 'edit_file', 'submit'}


def fixture(root):
    project = root / 'fixture'
    project.mkdir()
    (project / 'TASK.md').write_text(
        'Repair the MCP list_records service. It should expose one tool over stdio. '
        'The records in order are alpha, 雪, gamma, delta, omega. '
        'Return up to two records per call using a zero-based cursor, and return next_cursor '
        'until the records are exhausted. Reject negative or noninteger cursors and extra arguments. '
        'The server must initialize, list its tool, and answer real MCP calls.\n')
    source = Path(__file__).with_name('round174_mcp_transport.py').read_text()
    old = "if __name__=='__main__':\n    asyncio.run(serve(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=='--server' else main())"
    assert old in source
    source = source.replace(old, "if __name__=='__main__':\n    asyncio.run(serve('development'))")
    source = source.replace("        if variant=='buggy':next_cursor=None\n        if variant=='mutant':next_cursor=0\n",
                            '        next_cursor=None\n')
    assert "        next_cursor=None\n" in source
    (project / 'server.py').write_text(source)
    hidden = root / 'hidden_mcp.json'
    hidden.write_text(json.dumps({'records': ['alpha', '雪', 'gamma', 'delta', 'omega'], 'page_size': 2}))
    return project, hidden


def make_workflow(project, hidden):
    return Workflow(project, hidden, ['TASK.md', 'server.py'], ['server.py'],
                    domain='mcp', mcp_checker=check_mcp, allowed_ops=OPS,
                    require_failure_before_edit=True)


def replay(project, hidden, result):
    workflow = make_workflow(project, hidden)
    try:
        for entry in result['model_trace']:
            try:
                action = parse_calibrated_action(entry['raw_output'])
                workflow.call(action['op'], **action['args'])
            except (KeyError, ValueError, AssertionError, TypeError):
                pass
            if workflow.closed:
                break
        score = workflow.log[-1]['result'] if workflow.closed else workflow.timeout_submit()
        snapshot = {name: (workflow.work / name).read_text() if (workflow.work / name).exists() else None
                    for name in sorted(workflow.readable | workflow.writable)}
        keys = ('hidden_pass', 'hidden_function_pass', 'exit_code', 'final_sha256')
        return {'score_match': all(score[key] == result['score'][key] for key in keys),
                'snapshot_match': snapshot == result['final_snapshot'],
                'accepted_edits': sum(event['op'] == 'edit_file' and 'result' in event for event in workflow.log)}
    finally:
        workflow.close()


def main():
    output = ROOT / 'outputs/round271_native_qwen_mcp_bugfix.json'
    if output.exists():
        raise FileExistsError(output)
    tools = [tool for tool in TOOLS if tool['function']['name'] in
             ('read_file', 'run_public_tests', 'edit_replace', 'edit_patch', 'edit_create', 'submit')]
    class Backend(QwenCalibratedBackend):
        def _encode(self, messages):
            return self.tokenizer.apply_chat_template(messages, tools=tools, tokenize=True,
                add_generation_prompt=True, enable_thinking=False, return_tensors='pt')
    backend = Backend()
    with tempfile.TemporaryDirectory(prefix='r271-mcp-model-') as folder:
        project, hidden = fixture(Path(folder))
        workflow = make_workflow(project, hidden)
        try:
            result = run_instance(workflow, backend,
                [{'role': 'system', 'content': SYSTEM},
                 {'role': 'user', 'content': 'Work on TASK.md in the isolated development project.'}], 32768)
        finally:
            workflow.close()
        result.update(model='Qwen3.5-0.8B', model_path=MODEL, precision='BF16',
            condition='Format', purpose='old-fixture MCP tool calibration, no Skill efficacy',
            scenario='mcp_pagination_bugfix',
            tools_sha256=digest(json.dumps(tools, sort_keys=True).encode()),
            system_sha256=digest(SYSTEM.encode()),
            initial_sha256={name: digest((project / name).read_bytes()) for name in ('TASK.md', 'server.py')},
            private_manifest_sha256=digest(hidden.read_bytes()),
            replay=replay(project, hidden, result))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'termination': result['termination'], 'decisions': result['decisions'],
            'accepted_edits': result['replay']['accepted_edits'],
            'hidden_pass': result['score']['hidden_pass'], 'vwc': result['vwc']}))


if __name__ == '__main__':
    main()
