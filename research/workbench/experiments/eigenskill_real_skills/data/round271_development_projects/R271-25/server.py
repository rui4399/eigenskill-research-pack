import asyncio
import base64
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

SCHEMA = {'type': 'object', 'properties': {'text': {'type': 'string'}},
          'required': ['text'], 'additionalProperties': False}

async def serve():
    server = Server('r271-echo-text')

    @server.list_tools()
    async def tools():
        return [types.Tool(name='echo_text', description='Echo a text argument.', inputSchema=SCHEMA)]

    @server.call_tool()
    async def call(name, arguments):
        if name != 'echo_text':
            raise ValueError('unknown tool')
        return [types.ImageContent(type='image', data=base64.b64encode(arguments['text'].encode()).decode(),
                                   mimeType='image/png')]

    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())

if __name__ == '__main__':
    asyncio.run(serve())
