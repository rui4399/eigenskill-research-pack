"""Real MCP stdio through an unprivileged namespace and read-only project mount."""
import asyncio
import json
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]
VENV=Path('/home/rui/.venvs/eigenskill-r271-mcp')
SCRIPT=r'''
set -eu
root="$1"; project="$2"; venv="$3"
mount --make-rprivate /
mount -t tmpfs -o size=64m,nosuid,nodev tmpfs "$root"
mkdir -p "$root/usr" "$root/venv" "$root/work" "$root/tmp" "$root/dev"
mount --rbind /usr "$root/usr"
mount -o remount,bind,ro "$root/usr"
mount --bind "$venv" "$root/venv"
mount -o remount,bind,ro "$root/venv"
mount --bind "$project" "$root/work"
mount -o remount,bind,ro "$root/work"
ln -s usr/bin "$root/bin"
ln -s usr/lib "$root/lib"
ln -s usr/lib64 "$root/lib64"
touch "$root/dev/null"
mount --bind /dev/null "$root/dev/null"
exec /usr/sbin/chroot "$root" /venv/bin/python -I -B -c '
import ctypes,errno,runpy
libc=ctypes.CDLL(None,use_errno=True)
for cap in range(64):libc.prctl(24,cap,0,0,0)
class Header(ctypes.Structure):
    _fields_=[("version",ctypes.c_uint32),("pid",ctypes.c_int)]
class Data(ctypes.Structure):
    _fields_=[("effective",ctypes.c_uint32),("permitted",ctypes.c_uint32),("inheritable",ctypes.c_uint32)]
zero=(Data*2)()
assert libc.capset(ctypes.byref(Header(0x20080522,0)),zero)==0
assert libc.prctl(38,1,0,0,0)==0
seccomp=ctypes.CDLL("libseccomp.so.2")
seccomp.seccomp_init.restype=ctypes.c_void_p
seccomp.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32]
class ArgCmp(ctypes.Structure):
    _fields_=[("arg",ctypes.c_uint),("op",ctypes.c_int),("datum_a",ctypes.c_uint64),("datum_b",ctypes.c_uint64)]
seccomp.seccomp_rule_add_array.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32,ctypes.POINTER(ArgCmp)]
seccomp.seccomp_load.argtypes=[ctypes.c_void_p]
seccomp.seccomp_release.argtypes=[ctypes.c_void_p]
seccomp.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
filter=seccomp.seccomp_init(0x7fff0000)
assert filter
for name in (b"mount",b"umount2",b"pivot_root",b"ptrace",b"bpf",b"perf_event_open",b"keyctl",b"add_key",b"request_key",b"init_module",b"finit_module",b"delete_module",b"kexec_load",b"reboot",b"fork",b"vfork",b"execve",b"execveat",b"unshare",b"setns"):
    number=seccomp.seccomp_syscall_resolve_name(name)
    if number>=0:assert seccomp.seccomp_rule_add(filter,0x00050000|errno.EPERM,number,0)==0
clone=seccomp.seccomp_syscall_resolve_name(b"clone")
if clone>=0:
    cmp=(ArgCmp*1)(ArgCmp(0,7,0x00010000,0))
    assert seccomp.seccomp_rule_add_array(filter,0x00050000|errno.EPERM,clone,1,cmp)==0
clone3=seccomp.seccomp_syscall_resolve_name(b"clone3")
if clone3>=0:assert seccomp.seccomp_rule_add(filter,0x00050000|errno.ENOSYS,clone3,0)==0
assert seccomp.seccomp_load(filter)==0
seccomp.seccomp_release(filter)
runpy.run_path("/work/server.py",run_name="__main__")
'
'''

def parameters(project):
    root=tempfile.mkdtemp(prefix='r271-mcp-root-')
    args=['--user','--map-root-user','--mount','--net','--pid','--fork','/bin/sh','-c',SCRIPT,
          'fixture',root,str(Path(project).resolve()),str(VENV)]
    environment={'PATH':'/usr/bin:/bin','HOME':'/tmp','LANG':'C.UTF-8'}
    return StdioServerParameters(command='/usr/bin/prlimit',args=['--cpu=10','--as=536870912','--fsize=1048576','--nofile=64','--','unshare',*args],env=environment),root

async def trial(project):
    params,root=parameters(project)
    trace=[]
    try:
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write,read_timeout_seconds=timedelta(seconds=5)) as session:
                init=await session.initialize();trace.append(dict(method='initialize',result=init.model_dump(mode='json')))
                listing=await session.list_tools();trace.append(dict(method='tools/list',result=listing.model_dump(mode='json')))
                assert [tool.name for tool in listing.tools]==['list_records']
                records=[];cursor=0
                for _ in range(4):
                    result=await session.call_tool('list_records',{'cursor':cursor})
                    trace.append(dict(method='tools/call',cursor=cursor,result=result.model_dump(mode='json')))
                    body=json.loads(result.content[0].text);records.extend(body['items']);cursor=body['next_cursor']
                    if cursor is None:break
                invalid=await session.call_tool('list_records',{'cursor':-1})
                trace.append(dict(method='tools/call_invalid',result=invalid.model_dump(mode='json')))
        return dict(hidden_pass=records==['alpha','雪','gamma','delta','omega'] and invalid.isError,
                    records=records,invalid_rejected=invalid.isError,trace=trace)
    finally:shutil.rmtree(root)

async def main():
    with tempfile.TemporaryDirectory(prefix='r271-mcp-project-') as folder:
        project=Path(folder)
        source=Path(__file__).with_name('round174_mcp_transport.py').read_text()
        # Only the authored gold server branch is used in this isolation probe.
        (project/'server.py').write_text(source.replace("if __name__=='__main__':\n    asyncio.run(serve(sys.argv[2]) if len(sys.argv)>1 and sys.argv[1]=='--server' else main())", "if __name__=='__main__':\n    asyncio.run(serve('gold'))"))
        result=await asyncio.wait_for(trial(project),30)
    report=dict(authored_fixture=True,model_generations=0,real_stdio=True,namespace=True,**result)
    output=ROOT/'outputs/round271_mcp_isolated_authored_v5.json'
    if output.exists():raise FileExistsError(output)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(hidden_pass=result['hidden_pass'],invalid_rejected=result['invalid_rejected'])))

if __name__=='__main__':asyncio.run(main())
