"""Linux namespace runner for small Python development fixtures; no GPU needed."""
import json
import os
import resource
import subprocess
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=r'''
set -eu
mount --make-rprivate /
root="$1"
project="$2"
mount -t tmpfs -o size=32m,nosuid,nodev tmpfs "$root"
mkdir -p "$root/usr" "$root/work" "$root/tmp" "$root/dev"
mount --rbind /usr "$root/usr"
mount -o remount,bind,ro "$root/usr"
ln -s usr/bin "$root/bin"
ln -s usr/lib "$root/lib"
ln -s usr/lib64 "$root/lib64"
mount --bind "$project" "$root/work"
mount -o remount,bind,ro "$root/work"
touch "$root/dev/null"
mount --bind /dev/null "$root/dev/null"
exec /usr/sbin/chroot "$root" /usr/bin/python3 -I -B -c '
import ctypes, os, runpy
libc=ctypes.CDLL(None, use_errno=True)
for capability in range(64):
    result=libc.prctl(24,capability,0,0,0)
    assert result==0 or ctypes.get_errno()==22
assert libc.prctl(38,1,0,0,0)==0
class Header(ctypes.Structure):
    _fields_=[("version",ctypes.c_uint32),("pid",ctypes.c_int)]
class Data(ctypes.Structure):
    _fields_=[("effective",ctypes.c_uint32),("permitted",ctypes.c_uint32),("inheritable",ctypes.c_uint32)]
header=Header(0x20080522,0); data=(Data*2)()
assert libc.capset(ctypes.byref(header),ctypes.byref(data))==0
for capability in range(64):
    assert libc.prctl(23,capability,0,0,0) in (0,-1)
runpy.run_path("/work/tests.py",run_name="__main__")
'
'''

def limits():
    resource.setrlimit(resource.RLIMIT_CPU,(3,3))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
    resource.setrlimit(resource.RLIMIT_FSIZE,(1024**2,1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

def execute(project):
    with tempfile.TemporaryDirectory(prefix='eigenskill-root-') as root:
        try:
            p=subprocess.run(['unshare','--user','--map-root-user','--mount','--net','--pid','--fork',
                '/bin/sh','-c',SCRIPT,'fixture',root,str(Path(project).resolve())],
                cwd='/',env={'PATH':'/usr/bin:/bin'},capture_output=True,text=True,timeout=8,preexec_fn=limits)
            return dict(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,timeout=False)
        except subprocess.TimeoutExpired:
            return dict(exit_code=None,stdout='',stderr='wall_timeout',timeout=True)

def main():
    from round171_real_projects import CASES,test_source
    checks=[]
    with tempfile.TemporaryDirectory(prefix='eigenskill-probe-') as folder:
        project=Path(folder)
        sentinel=project.parent/('host-sentinel-'+str(os.getpid()))
        sentinel.write_text('host-only')
        try:
            probe=f'''import os, socket
from pathlib import Path
assert not Path({str(sentinel)!r}).exists()
assert not Path('/mnt/c/Users').exists()
assert not Path('/home/rui').exists()
assert not Path('/proc').exists()
try:
    Path('/work/forbidden').write_text('x')
    raise AssertionError('work must be read-only')
except OSError:
    pass
sock=socket.socket(); sock.settimeout(0.2)
assert sock.connect_ex(('1.1.1.1',443)) != 0
print('ISOLATION_PROBE_PASS')
'''
            (project/'tests.py').write_text(probe)
            result=execute(project)
            assert result['exit_code']==0 and 'ISOLATION_PROBE_PASS' in result['stdout'],result
            checks.append(dict(name='host_paths_network_and_readonly',**result))
            for name,case in CASES.items():
                (project/'tests.py').write_text(test_source(case))
                for variant in ('buggy','gold','mutant'):
                    (project/'solution.py').write_text(case[variant])
                    result=execute(project)
                    assert (result['exit_code']==0)==(variant=='gold'),(name,variant,result)
                    checks.append(dict(name=name,variant=variant,**result))
        finally:
            sentinel.unlink()
    report=dict(checks_passed=len(checks),model_generations=0,checks=checks,
        limitations='Linux kernel shared; runtime /usr visible read-only; no seccomp; not a security certification')
    (ROOT/'outputs'/'round172_namespace_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(checks_passed=len(checks),model_generations=0)))

if __name__=='__main__':main()
