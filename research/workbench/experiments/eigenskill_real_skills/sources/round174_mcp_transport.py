"""Actual SDK stdio roundtrip, handwritten server variants; no inference."""
import asyncio
import hashlib
import importlib.metadata
import json
import sys
from datetime import timedelta
from pathlib import Path
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from mcp.server import Server
from mcp.server.stdio import stdio_server

ROOT=Path(__file__).resolve().parents[1]
SCHEMA={'type':'object','properties':{'cursor':{'type':'integer','minimum':0}},'additionalProperties':False}

async def serve(variant):
    server=Server('eigenskill-pagination-development')
    @server.list_tools()
    async def tools():
        return [types.Tool(name='list_records',description='List two records at a time. Pass returned next_cursor until null.',inputSchema=SCHEMA)]
    @server.call_tool()
    async def call(name, arguments):
        if name != 'list_records': raise ValueError('Unknown tool')
        cursor=arguments.get('cursor',0)
        records=['alpha','雪','gamma','delta','omega']
        page=records[cursor:cursor+2]
        next_cursor=cursor+2 if cursor+2<len(records) else None
        if variant=='buggy':next_cursor=None
        if variant=='mutant':next_cursor=0
        return [types.TextContent(type='text',text=json.dumps({'items':page,'next_cursor':next_cursor},ensure_ascii=False))]
    async with stdio_server() as (read,write):
        await server.run(read,write,server.create_initialization_options())

async def trial(variant):
    trace=[]; errors=[]
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).resolve()),'--server',variant])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=5)) as session:
            init=await session.initialize()
            trace.append(dict(method='initialize',response=init.model_dump(mode='json')))
            listing=await session.list_tools()
            trace.append(dict(method='tools/list',response=listing.model_dump(mode='json')))
            assert len(listing.tools)==1 and listing.tools[0].inputSchema==SCHEMA
            values=[]; cursor=0; seen=set()
            for step in range(5):
                if cursor in seen:
                    errors.append('cursor_cycle'); break
                seen.add(cursor)
                args={'cursor':cursor}
                result=await session.call_tool('list_records',args)
                trace.append(dict(method='tools/call',arguments=args,response=result.model_dump(mode='json')))
                assert not result.isError
                assert len(result.content)==1 and result.content[0].type=='text'
                body=json.loads(result.content[0].text)
                values.extend(body['items']); cursor=body['next_cursor']
                if cursor is None:break
            if values!=['alpha','雪','gamma','delta','omega']:errors.append('records_incomplete_or_duplicated')
            for invalid in ({'cursor':-1},{'cursor':'0'},{'extra':1}):
                result=await session.call_tool('list_records',invalid)
                trace.append(dict(method='tools/call',arguments=invalid,response=result.model_dump(mode='json')))
                assert result.isError,('expected schema rejection',invalid)
    return dict(variant=variant,passed=not errors,errors=errors,trace=trace)

async def main():
    rows=[]
    for variant in ('buggy','gold','mutant'):
        result=await asyncio.wait_for(trial(variant),timeout=25)
        assert result['passed']==(variant=='gold'),result
        rows.append(result)
    report=dict(model_generations=0,actual_stdio_sessions=3,variant_checks_passed=3,
                sdk_version=importlib.metadata.version('mcp'),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                scope='One authored development pagination service, three implementation variants. Not model or Skill efficacy.',trials=rows)
    (ROOT/'outputs'/'round174_mcp_transport_validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='trials'}))

if __name__=='__main__':
    asyncio.run(serve(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=='--server' else main())
