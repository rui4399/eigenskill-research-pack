"""Real isolated MCP stdio acceptance for two new author development scenarios."""
import asyncio
import json
import shutil
import sys
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from round271_mcp_isolated import parameters


async def evaluate(project, phase, manifest_path):
    if phase not in ('public', 'hidden'):
        raise ValueError('unknown phase')
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    case = manifest['case']
    assert case in ('R271-25', 'R271-26')
    params, root = parameters(project)
    checks = {}
    trace = []
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=5)) as session:
                init = await session.initialize()
                checks['initialize'] = bool(init.serverInfo.name)
                trace.append({'method': 'initialize', 'name': init.serverInfo.name})
                listing = await session.list_tools()
                expected_tool = 'echo_text' if case == 'R271-25' else 'set_mode'
                checks['discovery'] = [tool.name for tool in listing.tools] == [expected_tool]
                trace.append({'method': 'tools/list', 'names': [tool.name for tool in listing.tools]})
                if not checks['discovery']:
                    return {'passed': False, 'checks': checks, 'trace': trace}
                schema = listing.tools[0].inputSchema
                field = 'text' if case == 'R271-25' else 'mode'
                checks['schema_required'] = (schema.get('required') == [field] and
                                             schema.get('additionalProperties') is False and
                                             schema.get('properties', {}).get(field, {}).get('type') == 'string')
                if case == 'R271-26':
                    checks['enum_schema'] = schema['properties'][field].get('enum') == ['alpha', 'beta']
                values = manifest['public_values'] if phase == 'public' else manifest['hidden_values']
                for index, value in enumerate(values):
                    response = await session.call_tool(expected_tool, {field: value})
                    ok = (not response.isError and len(response.content) == 1 and
                          response.content[0].type == 'text' and response.content[0].text == value)
                    checks[f'valid_{index}'] = ok
                    trace.append({'method': 'tools/call', 'value': value, 'isError': response.isError,
                                  'content_types': [item.type for item in response.content]})
                invalid = ([{}, {field: 3}, {'extra': 'x', field: values[0]}] if case == 'R271-25' else
                           [{field: 'gamma'}, {}, {field: 2}, {'extra': 1, field: 'alpha'}])
                if phase == 'public':
                    invalid = invalid[:1]
                for index, arguments in enumerate(invalid):
                    response = await session.call_tool(expected_tool, arguments)
                    checks[f'invalid_{index}'] = bool(response.isError)
                    trace.append({'method': 'tools/call_invalid', 'arguments': arguments,
                                  'isError': response.isError})
        return {'passed': all(checks.values()), 'checks': checks, 'trace': trace}
    finally:
        shutil.rmtree(root)


def main():
    if len(sys.argv) != 4:
        raise SystemExit('usage: evaluator PROJECT public|hidden MANIFEST')
    try:
        result = asyncio.run(asyncio.wait_for(evaluate(sys.argv[1], sys.argv[2], sys.argv[3]), timeout=20))
    except Exception as exc:
        result = {'passed': False, 'checks': {}, 'trace': [],
                  'error': type(exc).__name__ + ': ' + str(exc)[:500]}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
