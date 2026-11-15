"""Second MCP interface calibration, with a short service and explicit edit syntax."""
import json
import tempfile
from pathlib import Path

from round271_mcp_checker import check_mcp
from round271_model_loop import run_instance
from round271_native_tools import QwenCalibratedBackend, TOOLS
from round271_native_qwen_mcp import make_workflow, replay
from round271_qwen_smoke import MODEL, ROOT
from round271_workflow_engine import digest

SERVER = '''import asyncio
import json
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

SCHEMA = {'type':'object','properties':{'cursor':{'type':'integer','minimum':0}},'additionalProperties':False}

async def serve():
    server = Server('pagination-development')
    @server.list_tools()
    async def tools():
        return [types.Tool(name='list_records', description='Return records two at a time.', inputSchema=SCHEMA)]
    @server.call_tool()
    async def call(name, arguments):
        if name != 'list_records':
            raise ValueError('Unknown tool')
        cursor = arguments.get('cursor', 0)
        records = ['alpha', '雪', 'gamma', 'delta', 'omega']
        page = records[cursor:cursor+2]
        next_cursor = None
        return [types.TextContent(type='text', text=json.dumps({'items':page, 'next_cursor':next_cursor}, ensure_ascii=False))]
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())

if __name__ == '__main__':
    asyncio.run(serve())
'''

SYSTEM = ('Use the available functions to work on TASK.md. Read TASK.md and server.py, run public checks, '
          'make the smallest local edit, rerun public checks, and submit. One function call per turn. '
          'For a one-line change, call edit_replace with path, expected_revision, old and new. '
          'The old and new values should be short exact snippets copied from server.py, not a whole function. '
          'Copy expected_revision from the latest tool result. Hidden checks are unavailable until submit.')


def fixture(root):
    project = root / 'fixture'
    project.mkdir()
    (project / 'TASK.md').write_text(
        'Repair the MCP list_records service. The records in order are alpha, 雪, gamma, delta, omega. '
        'Return up to two records per call using a zero-based cursor and return next_cursor until exhausted. '
        'Reject negative or noninteger cursors and extra arguments. The server must pass actual MCP stdio checks.\n')
    (project / 'server.py').write_text(SERVER)
    hidden = root / 'hidden_mcp.json'
    hidden.write_text(json.dumps({'records': ['alpha', '雪', 'gamma', 'delta', 'omega'], 'page_size': 2}))
    return project, hidden


def main():
    output = ROOT / 'outputs/round271_native_qwen_mcp_bugfix_v2.json'
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix='r271-mcp-v2-reference-') as folder:
        reference_project, reference_hidden = fixture(Path(folder))
        defective = check_mcp(reference_project, 'public', reference_hidden)
        reference_file = reference_project / 'server.py'
        reference_file.write_text(SERVER.replace('next_cursor = None',
            'next_cursor = cursor + 2 if cursor + 2 < len(records) else None'))
        repaired_public = check_mcp(reference_project, 'public', reference_hidden)
        repaired_hidden = check_mcp(reference_project, 'hidden', reference_hidden)
        preflight = {'defective_public_fails': not defective['mcp_pass'],
            'reference_public_passes': repaired_public['mcp_pass'],
            'reference_hidden_passes': repaired_hidden['mcp_pass']}
        assert all(preflight.values()), preflight
    tools = [tool for tool in TOOLS if tool['function']['name'] in
             ('read_file', 'run_public_tests', 'edit_replace', 'edit_patch', 'edit_create', 'submit')]
    class Backend(QwenCalibratedBackend):
        def _encode(self, messages):
            return self.tokenizer.apply_chat_template(messages, tools=tools, tokenize=True,
                add_generation_prompt=True, enable_thinking=False, return_tensors='pt')
    backend = Backend()
    with tempfile.TemporaryDirectory(prefix='r271-mcp-model-v2-') as folder:
        project, hidden = fixture(Path(folder))
        workflow = make_workflow(project, hidden)
        try:
            result = run_instance(workflow, backend,
                [{'role': 'system', 'content': SYSTEM},
                 {'role': 'user', 'content': 'Work on TASK.md in the isolated development project.'}], 32768)
        finally:
            workflow.close()
        result.update(model='Qwen3.5-0.8B', model_path=MODEL, precision='BF16',
            condition='Format', purpose='adaptive old-fixture MCP tool calibration, no Skill efficacy',
            scenario='mcp_pagination_bugfix_short_service',
            tools_sha256=digest(json.dumps(tools, sort_keys=True).encode()),
            system_sha256=digest(SYSTEM.encode()),
            initial_sha256={name: digest((project / name).read_bytes()) for name in ('TASK.md', 'server.py')},
            private_manifest_sha256=digest(hidden.read_bytes()),
            reference_preflight=preflight,
            replay=replay(project, hidden, result))
        assert result['replay']['score_match'] and result['replay']['snapshot_match']
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'termination': result['termination'], 'decisions': result['decisions'],
            'accepted_edits': result['replay']['accepted_edits'],
            'hidden_pass': result['score']['hidden_pass'], 'vwc': result['vwc']}))


if __name__ == '__main__':
    main()
