"""Public and hidden MCP stdio checks for the old pagination development fixture."""
import asyncio
import json
import shutil
import sys
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from round271_mcp_isolated import parameters


async def evaluate(project, phase, hidden_manifest):
    if phase not in ('public', 'hidden'):
        raise ValueError('invalid evaluation phase')
    expected = json.loads(Path(hidden_manifest).read_text())
    if set(expected) != {'records', 'page_size'}:
        raise ValueError('invalid private MCP expectation')
    params, root = parameters(project)
    trace = []
    checks = {}
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=5)) as session:
                init = await session.initialize()
                checks['initialize'] = bool(init.serverInfo.name)
                trace.append({'method': 'initialize', 'server': init.serverInfo.name})

                listing = await session.list_tools()
                names = [tool.name for tool in listing.tools]
                checks['tools_list'] = names == ['list_records']
                trace.append({'method': 'tools/list', 'names': names})
                if not checks['tools_list']:
                    return {'passed': False, 'phase': phase, 'checks': checks, 'trace': trace}

                schema = listing.tools[0].inputSchema
                checks['cursor_schema'] = (schema.get('type') == 'object'
                    and schema.get('properties', {}).get('cursor', {}).get('type') == 'integer'
                    and schema.get('properties', {}).get('cursor', {}).get('minimum') == 0
                    and schema.get('additionalProperties') is False)

                records = []
                cursor = 0
                seen = set()
                limit = 1 if phase == 'public' else len(expected['records']) + 1
                next_cursor = None
                for _ in range(limit):
                    if cursor in seen:
                        checks['cursor_cycle'] = False
                        break
                    seen.add(cursor)
                    response = await session.call_tool('list_records', {'cursor': cursor})
                    if response.isError or len(response.content) != 1 or response.content[0].type != 'text':
                        checks['valid_call'] = False
                        trace.append({'method': 'tools/call', 'cursor': cursor, 'isError': response.isError})
                        break
                    body = json.loads(response.content[0].text)
                    items = body.get('items')
                    next_cursor = body.get('next_cursor')
                    trace.append({'method': 'tools/call', 'cursor': cursor, 'items': items, 'next_cursor': next_cursor})
                    if not isinstance(items, list) or len(items) > expected['page_size']:
                        checks['page_size'] = False
                        break
                    records.extend(items)
                    if next_cursor is None:
                        break
                    if type(next_cursor) is not int or next_cursor <= cursor:
                        checks['cursor_progress'] = False
                        break
                    cursor = next_cursor

                wanted = expected['records'] if phase == 'hidden' else expected['records'][:expected['page_size']]
                checks['records'] = records == wanted
                checks['next_cursor'] = next_cursor == (None if phase == 'hidden' else expected['page_size'])
                invalid_arguments = [{'cursor': -1}] if phase == 'public' else [
                    {'cursor': -1}, {'cursor': '0'}, {'extra': 1}]
                for idx, arguments in enumerate(invalid_arguments):
                    response = await session.call_tool('list_records', arguments)
                    checks[f'invalid_{idx}'] = bool(response.isError)
                    trace.append({'method': 'tools/call_invalid', 'arguments': arguments, 'isError': response.isError})
        return {'passed': all(checks.values()), 'phase': phase, 'checks': checks, 'trace': trace}
    finally:
        shutil.rmtree(root)


def main():
    if len(sys.argv) != 4:
        raise SystemExit('usage: round271_mcp_evaluate.py PROJECT public|hidden HIDDEN_MANIFEST')
    try:
        result = asyncio.run(asyncio.wait_for(evaluate(sys.argv[1], sys.argv[2], sys.argv[3]), timeout=20))
    except Exception as exc:
        result = {'passed': False, 'phase': sys.argv[2], 'checks': {}, 'trace': [],
                  'error': type(exc).__name__ + ': ' + str(exc)[:600]}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
