"""Helpers for shared runtime fixture processes and fault injection."""
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import time


def shell_command(wrapper, program, *arguments):
    return [str(wrapper), '--hull-shell', '-c', program, 'bash', *arguments]


def cleanup_process(process, timeout=25):
    """Terminate, reap and close captured pipes even after early exit."""
    try:
        if process.poll() is None:
            process.terminate()
        try:
            process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.wait(timeout=5)
    finally:
        for pipe in (process.stdin, process.stdout, process.stderr):
            if pipe is not None and not pipe.closed:
                pipe.close()


def wait_marker(test, process, marker, timeout):
    deadline = time.monotonic() + timeout
    data = bytearray()
    while True:
        ready, _, _ = select.select([process.stdout], [], [], max(0, deadline - time.monotonic()))
        test.assertTrue(ready, f'{marker} readiness timed out')
        byte = os.read(process.stdout.fileno(), 1)
        if byte in (b'', b'\n'):
            break
        data.extend(byte)
        test.assertLess(time.monotonic(), deadline, f'{marker} readiness timed out')
    line = data.decode(process.stdout.encoding, errors='replace').strip()
    if not byte and line != marker and process.poll() is not None:
        try:
            _, error = process.communicate(timeout=5)
        except subprocess.TimeoutExpired as failure:
            error = failure.stderr or ''
        test.fail(f'expected {marker}, got {line!r}: {error}')
    test.assertEqual(line, marker)


def qualify_then_start(test, wrapper, cwd, environment):
    """Qualify the actual installation using the same launch environment."""
    result = subprocess.run(['bash', str(wrapper), '--hull-qualify'], cwd=cwd,
                            env=environment, capture_output=True, text=True, timeout=600)
    test.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    process = subprocess.Popen(['bash', str(wrapper), '--hull-shell'], cwd=cwd, env=environment,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    test.addCleanup(cleanup_process, process)
    return process


NO_ENGINE_PROGRAM = ('set -Eeuo pipefail\ntest -z "${CONTAINER_HOST+x}${DOCKER_HOST+x}"\n'
                     'echo NO_ENGINE_READY\nread -r _\necho NO_ENGINE_OK\n')


def write_fault_shim(path, fault, runtime, *, protocol=None):
    """Resolve Podman once; missing test controls transparently delegate."""
    real = shutil.which('podman')
    if real is None:
        raise RuntimeError('Podman executable is required for fault injection')
    source = f'''#!{sys.executable}
import os,pathlib,re,signal,subprocess,sys,time
real={str(Path(real).resolve())!r}
runtime=pathlib.Path({str(Path(runtime).resolve())!r})
args=sys.argv[1:]
role=os.environ.get('NETWORK_ROLE')
def owns_create():
    return (args and args[0]=='create' and role and '--cidfile' in args
            and pathlib.Path(args[args.index('--cidfile')+1]).resolve().is_relative_to(runtime)
            and any(a.startswith(role+'=') for a in args))
def proxy_session():
    for p in runtime.glob('session.*/proxy.id'):
        try:
            if p.read_text().strip()==args[-1]: return p.parent
        except FileNotFoundError:
            continue
    return None
'''
    bodies = {
        'creation': '''phase=os.environ.get('NETWORK_PHASE'); marker=os.environ.get('NETWORK_MARKER')
if phase and marker and owns_create():
    if phase=='before': sys.exit(17)
    result=subprocess.run([real,*args],capture_output=True,text=True)
    sys.stdout.write(result.stdout); sys.stdout.flush()
    sys.stderr.write(result.stderr); sys.stderr.flush()
    if result.returncode: sys.exit(result.returncode)
    pathlib.Path(marker).write_text('created')
    if phase=='after': sys.exit(17)
    time.sleep(300)
''',
        'bootstrap': '''bind=os.environ.get('NETWORK_INJECTED_BIND')
if bind and owns_create():
    args[1:1]=['--volume',bind+':/tmp/untrusted-nested:rw']
''',
        'stalled': '''selected=proxy_session() if args and args[0]=='rm' and role else None
if selected:
    owner=subprocess.run([real,'inspect','--format','{{index .Config.Labels "'+role+'"}}',args[-1]],capture_output=True,text=True)
    if owner.returncode==0 and owner.stdout.strip()==selected.name:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        time.sleep(300)
''',
        'readiness': '''case=os.environ.get('NETWORK_READY_CASE')
selected=proxy_session() if args and args[0]=='start' and case else None
if selected:
    result=subprocess.run([real,*args],capture_output=True,text=True)
    if result.returncode==0:
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            paths=list(selected.glob('transport/ready'))
            if paths:
                ready=paths[0].read_text()
                if case=='tls': ready=re.sub(r' tls=\\S+', '', ready)
                elif case=='guard': ready=ready.replace(' guard=', ' guard=wrong')
                elif case=='protocol': ready=ready.replace(' mux=@MUX@', ' mux=@PREVIOUS@')
                else: ready='wrong-policy '+ready
                paths[0].write_text(ready); break
            time.sleep(.02)
    sys.stdout.write(result.stdout); sys.stderr.write(result.stderr); sys.exit(result.returncode)
''',
    }
    body = bodies[fault]
    if fault == 'readiness':
        body = body.replace('@MUX@', str(protocol)).replace('@PREVIOUS@', str(protocol - 1))
    path.write_text(source + body + 'os.execv(real,[real,*args])\n')
    path.chmod(0o700)
