"""Exercise the same MCP subprocess boundary with a disposable probe program."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from round271_mcp_isolated import ROOT, parameters


PROBE = r'''
import ctypes, json, os, resource, socket, threading

def attempt(fn):
    try:
        fn()
        return 'allowed'
    except Exception as exc:
        return type(exc).__name__ + ': ' + str(exc)

libc = ctypes.CDLL(None, use_errno=True)
class CapHeader(ctypes.Structure):
    _fields_ = [('version', ctypes.c_uint32), ('pid', ctypes.c_int)]
class CapData(ctypes.Structure):
    _fields_ = [('effective', ctypes.c_uint32), ('permitted', ctypes.c_uint32), ('inheritable', ctypes.c_uint32)]
caps = (CapData * 2)()
cap_status = libc.capget(ctypes.byref(CapHeader(0x20080522, 0)), caps)
effective_caps = caps[0].effective | (caps[1].effective << 32)

def probe_network():
    with socket.socket() as sock:
        sock.settimeout(0.5)
        sock.connect(('192.0.2.1', 80))

def probe_mount():
    os.mkdir('/tmp/mount-probe')
    status = libc.mount(b'tmpfs', b'/tmp/mount-probe', b'tmpfs', 0, b'size=4096')
    if status == 0:
        libc.umount(b'/tmp/mount-probe')
        return
    raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))

def probe_thread():
    worker = threading.Thread(target=lambda: None)
    worker.start()
    worker.join(timeout=1)
    assert not worker.is_alive()

def probe_fork():
    pid = os.fork()
    if pid == 0:
        os._exit(0)
    os.waitpid(pid, 0)

result = {
    'uid': os.getuid(),
    'gid': os.getgid(),
    'capget_status': cap_status,
    'effective_caps': effective_caps,
    'no_new_privs': libc.prctl(39, 0, 0, 0, 0),
    'cpu_limit': resource.getrlimit(resource.RLIMIT_CPU),
    'memory_limit': resource.getrlimit(resource.RLIMIT_AS),
    'file_limit': resource.getrlimit(resource.RLIMIT_FSIZE),
    'fd_limit': resource.getrlimit(resource.RLIMIT_NOFILE),
    'outside_read': attempt(lambda: open('/etc/passwd', 'rb').read(1)),
    'project_write': attempt(lambda: open('/work/probe-write', 'w').write('x')),
    'venv_write': attempt(lambda: open('/venv/probe-write', 'w').write('x')),
    'usr_write': attempt(lambda: open('/usr/probe-write', 'w').write('x')),
    'network_connect': attempt(probe_network),
    'mount': attempt(probe_mount),
    'thread': attempt(probe_thread),
    'fork': attempt(probe_fork),
    'inherited_canary': os.environ.get('R271_SECRET_CANARY'),
}
print(json.dumps(result))
'''


def main():
    with tempfile.TemporaryDirectory(prefix='r271-mcp-probe-') as folder:
        project = Path(folder)
        (project / 'server.py').write_text(PROBE)
        params, root = parameters(project)
        try:
            os.environ['R271_SECRET_CANARY'] = 'must-not-be-inherited'
            try:
                completed = subprocess.run([params.command, *params.args], capture_output=True, text=True, timeout=20, env=params.env)
            finally:
                os.environ.pop('R271_SECRET_CANARY', None)
        finally:
            shutil.rmtree(root)
    if completed.returncode:
        raise RuntimeError(f'sandbox probe exited {completed.returncode}: {completed.stderr[-2000:]}')
    report = json.loads(completed.stdout)
    output = ROOT / 'outputs/round271_mcp_sandbox_probe_v4.json'
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
