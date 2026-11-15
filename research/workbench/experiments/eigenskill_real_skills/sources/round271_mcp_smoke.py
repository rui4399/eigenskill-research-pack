"""Authored MCP fixture, real stdio transport in an isolated development directory."""
import asyncio
import json
import shutil
import sys
import tempfile
from pathlib import Path
from datetime import timedelta
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(__file__).with_name('round174_mcp_transport.py')

async def trial(folder,variant):
    params=StdioServerParameters(command=sys.executable,args=[str(folder/'server.py'),'--server',variant])
    trace=[];items=[]
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=5)) as session:
            init=await session.initialize();trace.append(dict(method='initialize',result=init.model_dump(mode='json')))
            listing=await session.list_tools();trace.append(dict(method='tools/list',result=listing.model_dump(mode='json')))
            assert [t.name for t in listing.tools]==['list_records']
            cursor=0
            for _ in range(4):
                response=await session.call_tool('list_records',{'cursor':cursor})
                trace.append(dict(method='tools/call',cursor=cursor,result=response.model_dump(mode='json')))
                body=json.loads(response.content[0].text);items.extend(body['items'])
                cursor=body['next_cursor']
                if cursor is None:break
            bad=await session.call_tool('list_records',{'cursor':-1})
            trace.append(dict(method='tools/call_invalid',result=bad.model_dump(mode='json')))
    return dict(variant=variant,hidden_pass=items==['alpha','雪','gamma','delta','omega'] and bad.isError,
                invalid_rejected=bad.isError,items=items,trace=trace)

async def main():
    with tempfile.TemporaryDirectory(prefix='r271-mcp-authored-') as temp:
        folder=Path(temp);shutil.copy2(SOURCE,folder/'server.py')
        rows=[await asyncio.wait_for(trial(folder,v),30) for v in ('gold','buggy')]
    assert rows[0]['hidden_pass'] and not rows[1]['hidden_pass']
    report=dict(model_generations=0,authored_fixture=True,real_stdio=True,trials=rows,
        limitation='SDK server is authored and runs outside the R271 model-code sandbox; not a model-generated MCP task.')
    output=ROOT/'outputs/round271_mcp_authored_smoke.json'
    if output.exists():raise FileExistsError(output)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(gold_pass=rows[0]['hidden_pass'],buggy_pass=rows[1]['hidden_pass'],invalid_rejected=rows[0]['invalid_rejected'])))

if __name__=='__main__':asyncio.run(main())
