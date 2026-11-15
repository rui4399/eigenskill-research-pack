import asyncio
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

SCHEMA = {'type': 'object', 'properties': {'mode': {'type': 'string', 'enum': ['alpha', 'beta']}},
          'required': ['mode'], 'additionalProperties': False}

async def serve():
    server = Server('r271-mode')

    @server.list_tools()
    async def tools():
        return [types.Tool(name='set_mode', description='Select a mode.', inputSchema=SCHEMA)]

    @server.call_tool()
    async def call(name, arguments):
        if name != 'set_mode':
            raise ValueError('unknown tool')
        if arguments['mode'] not in ('alpha', 'beta'):
            raise ValueError('invalid mode')
        return [types.TextContent(type='text', text=arguments['mode'])]

    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())

if __name__ == '__main__':
    asyncio.run(serve())
