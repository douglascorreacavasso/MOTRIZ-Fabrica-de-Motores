"""Fail-closed Linux Python runner. No arbitrary commands, no implicit execution."""
import ctypes
import hashlib
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_INPUT = 65536
MAX_OUTPUT = 1024 * 1024
PYTHON = Path('/usr/bin/python3').resolve()


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _namespaces():
    return [os.readlink("/proc/self/ns/" + name) for name in ("user", "mnt", "net", "pid")]


def _jail(root, ready, memory, seconds):
    import resource
    parent = json.loads(os.environ.pop("CERBERUS_PARENT_NS", "[]"))
    if len(parent) != 4 or any(a == b for a, b in zip(parent, _namespaces())):
        raise RuntimeError("Namespace isolation not established")
    # Only called inside new user, mount, network and PID namespaces.
    libc = ctypes.CDLL(None, use_errno=True)
    def checked(value):
        if value != 0:
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err))
    def mount(source, dest, flags):
        checked(libc.mount(os.fsencode(source) if source else None,
                           os.fsencode(dest), None, ctypes.c_ulong(flags), None))
    mount(None, '/', (1 << 18) | 16384)  # MS_PRIVATE | MS_REC
    for source, target in [('/usr/lib', 'usr/lib'), (str(PYTHON), 'usr/bin/' + PYTHON.name), ('/lib64', 'lib64')]:
        dest = str(Path(root) / target)
        mount(source, dest, 4096)  # bind
        mount(None, dest, 4096 | 32 | 1 | 2 | 4)  # remount RO, nosuid, nodev
    os.chroot(root)
    os.chdir('/work')
    os.umask(0o077)
    for kind, value in [(resource.RLIMIT_AS, memory * 1024 * 1024),
                        (resource.RLIMIT_CPU, seconds), (resource.RLIMIT_FSIZE, MAX_OUTPUT),
                        (resource.RLIMIT_NOFILE, 64), (resource.RLIMIT_NPROC, 32), (resource.RLIMIT_CORE, 0)]:
        resource.setrlimit(kind, (value, value))
    # Prevent regaining namespace root capabilities across exec.
    checked(libc.prctl(28, 3, 0, 0, 0))  # SECBIT_NOROOT | LOCKED
    checked(libc.prctl(38, 1, 0, 0, 0))  # NO_NEW_PRIVS
    class Header(ctypes.Structure):
        _fields_ = [('version', ctypes.c_uint32), ('pid', ctypes.c_int)]
    class Data(ctypes.Structure):
        _fields_ = [('effective', ctypes.c_uint32), ('permitted', ctypes.c_uint32), ('inheritable', ctypes.c_uint32)]
    header, data = Header(0x20080522, 0), (Data * 2)()
    checked(libc.capset(ctypes.byref(header), ctypes.byref(data)))
    os.write(ready, b'1')
    os.close(ready)
    os.execve(str(PYTHON), ['python3', '-I', '-B', '-S', '/work/target.py'],
              {'PATH': '/usr/bin', 'HOME': '/work', 'TMPDIR': '/work', 'LANG': 'C.UTF-8'})


def run_python(script, value, *, timeout=3, memory_mb=128):
    """Copy one approved UTF-8 Python script, feed JSON stdin, return captured evidence.

    Linux x86-64 Debian-style system runtime, stdlib only. No network, host data,
    inherited secrets or mounting the target directory. Not a certification for
    executing malicious code; aggregate resource control needs cgroups/VM.
    """
    if not (type(memory_mb) is int and isinstance(timeout, (int, float)) and 0.1 <= timeout <= 60 and 32 <= memory_mb <= 1024):
        raise ValueError('Invalid resource budget')
    payload = canonical(value).encode('ascii')
    if len(payload) > MAX_INPUT:
        raise ValueError('Input too large')
    script = Path(script)
    if not script.is_file() or script.stat().st_size > 1024 * 1024:
        raise ValueError('Expected a single Python file <= 1 MiB')
    code = script.read_bytes()
    code.decode('utf-8')
    digest = hashlib.sha256(code).hexdigest()
    result = {'script_sha256': digest, 'status': 'BLOCKED', 'exit_code': None,
              'stdout': '', 'stderr': '', 'timed_out': False, 'isolated': False,
              'timeout_s': timeout, 'memory_mb': memory_mb}
    unshare = shutil.which('unshare')
    if not (sys.platform == 'linux' and os.uname().machine == 'x86_64' and unshare and PYTHON.is_file() and Path('/lib64').is_dir()):
        result['stderr'] = 'Required Linux namespace/runtime unavailable'
        return result
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='cerberus-jail-') as tmp:
        root = Path(tmp) / 'root'
        for name in ['usr/lib', 'usr/bin', 'lib64', 'work']:
            (root / name).mkdir(parents=True, exist_ok=True)
        (root / 'lib').symlink_to('usr/lib')
        (root / 'usr/bin' / PYTHON.name).touch()
        (root / 'work/target.py').write_bytes(code)
        read_fd, write_fd = os.pipe()
        try:
            with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
                cmd = [unshare, '--user', '--map-root-user', '--mount', '--net', '--pid', '--fork', '--kill-child=SIGKILL',
                       str(PYTHON), str(Path(__file__).resolve()), '--jail', str(root), str(write_fd), str(memory_mb), str(max(1, int(timeout) + 1))]
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr,
                                        cwd=tmp, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8',
                                                      'CERBERUS_PARENT_NS': canonical(_namespaces())},
                                        start_new_session=True, pass_fds=(write_fd,))
                os.close(write_fd)
                write_fd = None
                try:
                    proc.communicate(payload, timeout=timeout)
                except subprocess.TimeoutExpired:
                    result['timed_out'] = True
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.communicate()
                result['exit_code'] = proc.returncode
                os.set_blocking(read_fd, False)
                try:
                    result['isolated'] = os.read(read_fd, 1) == b'1'
                except BlockingIOError:
                    pass
                for key, stream in [('stdout', stdout), ('stderr', stderr)]:
                    stream.seek(0, os.SEEK_END)
                    result[key + '_limit_reached'] = stream.tell() >= MAX_OUTPUT
                    stream.seek(0)
                    result[key] = stream.read(MAX_OUTPUT).decode('utf-8', errors='replace')
        finally:
            os.close(read_fd)
            if write_fd is not None:
                os.close(write_fd)
    result['duration_s'] = round(time.monotonic() - start, 6)
    if result['isolated']:
        result['status'] = 'PASS' if result['exit_code'] == 0 and not result['timed_out'] and not (result['stdout_limit_reached'] or result['stderr_limit_reached']) else 'FAIL'
    return result


class RegressionStore:
    """Append-only observations, deduplicated permanent case definitions."""
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS regression_cases(id TEXT PRIMARY KEY,target TEXT NOT NULL,input TEXT NOT NULL,expected TEXT NOT NULL,first_sha TEXT NOT NULL,budget TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS regression_runs(id INTEGER PRIMARY KEY,case_id TEXT NOT NULL,observed_at TEXT DEFAULT CURRENT_TIMESTAMP,evidence TEXT NOT NULL);''')

    def check(self, target, script, value, expected, **budget):
        if not target or len(target) > 200:
            raise ValueError('Invalid target identity')
        input_json, expected_json = canonical(value), canonical(expected)
        limits = {'timeout': budget.get('timeout', 3), 'memory_mb': budget.get('memory_mb', 128)}
        if set(budget) - set(limits):
            raise ValueError('Unknown budget field')
        case_id = hashlib.sha256(canonical([target, value, expected, limits]).encode()).hexdigest()
        result = run_python(script, value, **limits)
        if result['status'] == 'PASS':
            try:
                matches = canonical(json.loads(result['stdout'])) == expected_json
            except (ValueError, TypeError):
                matches = False
            if not matches:
                result['status'] = 'FAIL'
                result['reason'] = 'JSON output differs from expected'
        result['case_id'] = case_id
        with sqlite3.connect(self.path) as db:
            if result['status'] == 'FAIL':
                db.execute('INSERT OR IGNORE INTO regression_cases VALUES(?,?,?,?,?,?)',
                           (case_id, target, input_json, expected_json, result['script_sha256'], canonical(limits)))
            if db.execute('SELECT 1 FROM regression_cases WHERE id=?', (case_id,)).fetchone():
                db.execute('INSERT INTO regression_runs(case_id,evidence) VALUES(?,?)', (case_id, canonical(result)))
        return result

    def replay(self, target, script):
        with sqlite3.connect(self.path) as db:
            cases = db.execute('SELECT input,expected,budget FROM regression_cases WHERE target=? ORDER BY id', (target,)).fetchall()
        return [self.check(target, script, json.loads(value), json.loads(expected), **json.loads(limits))
                for value, expected, limits in cases]

    def campaign(self, target, script, cases, **budget):
        # Never drop old failures even when fixed. Replay before new cases.
        return {'regressions': self.replay(target, script),
                'new_cases': [self.check(target, script, value, expected, **budget) for value, expected in cases]}


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Explicit execution of an authorized standalone Python target')
    parser.add_argument('script'); parser.add_argument('cases', help='JSON list with input and expected fields')
    parser.add_argument('--target', required=True); parser.add_argument('--db', required=True)
    parser.add_argument('--timeout', type=float, default=3); parser.add_argument('--memory-mb', type=int, default=128)
    args = parser.parse_args()
    cases = json.loads(Path(args.cases).read_text(encoding='utf-8'))
    if not isinstance(cases, list) or len(cases) > 1000:
        parser.error('Expected a list of up to 1000 cases')
    report = RegressionStore(args.db).campaign(args.target, args.script,
            [(case['input'], case['expected']) for case in cases], timeout=args.timeout, memory_mb=args.memory_mb)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    states = [row['status'] for rows in report.values() for row in rows]
    return 3 if 'FAIL' in states else 2 if 'BLOCKED' in states or not states else 0


if __name__ == '__main__':
    if len(sys.argv) == 6 and sys.argv[1] == '--jail':
        _jail(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    else:
        raise SystemExit(main())
