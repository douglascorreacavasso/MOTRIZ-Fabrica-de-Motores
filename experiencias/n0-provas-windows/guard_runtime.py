"""Protective audit hook for reviewed benign MOTRIZ test motors.

Not an OS sandbox and not sufficient to run arbitrary hostile code. Call only
in a disposable child process, after reading and validating synthetic inputs.
Supply exact reviewed dependency roots; never grant a whole user home.
"""
import os
import sys

def install(allowed_roots):
    roots = tuple(os.path.normcase(os.path.realpath(os.fspath(p))) for p in allowed_roots)
    if not roots:
        raise ValueError("explicit read roots required")
    sys.dont_write_bytecode = True

    def guard(event, args):
        if event == "open":
            path, mode, flags = args
            if isinstance(path, int):
                if path not in (0, 1, 2):
                    raise PermissionError("guard descriptor")
                return
            if isinstance(mode, str) and any(x in mode for x in "wax+"):
                raise PermissionError("guard write")
            if isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                raise PermissionError("guard write flags")
            if isinstance(path, (str, bytes, os.PathLike)):
                target = os.path.normcase(os.path.realpath(os.fsdecode(path)))
                if not any(target == r or target.startswith(r + os.sep) for r in roots):
                    raise PermissionError("guard read outside reviewed roots")
        if event.startswith(("socket.", "subprocess.", "winreg.", "http.client.", "urllib.")) or event in (
            "os.system", "os.spawn", "os.exec", "os.posix_spawn", "os.remove",
            "os.rename", "os.rmdir", "os.mkdir", "os.truncate", "os.chmod",
            "os.chown", "os.link", "os.symlink", "os.putenv", "os.unsetenv",
            "shutil.copyfile"
        ):
            raise PermissionError("guard side effect " + event)
    sys.addaudithook(guard)
