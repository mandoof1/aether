import subprocess
import shutil
import pyperclip
from pathlib import Path
from aether.config import settings


def _check_path_safe(path_str: str) -> bool:
    p = Path(path_str).resolve()
    return any(str(p).startswith(d) for d in settings.sandbox_dirs)


async def file_read(path: str) -> str:
    if not _check_path_safe(path):
        return f"Access denied: '{path}' is outside sandboxed directories"
    try:
        content = Path(path).read_text(encoding="utf-8", errors="replace")
        return content[:5000]
    except Exception as e:
        return f"Read failed: {e}"


async def file_write(path: str, content: str) -> str:
    if not _check_path_safe(path):
        return f"Access denied: '{path}' is outside sandboxed directories"
    try:
        Path(path).write_text(content)
        return f"Written {len(content)} bytes to {path}"
    except Exception as e:
        return f"Write failed: {e}"


async def clipboard_get() -> str:
    return pyperclip.paste()


async def clipboard_set(text: str) -> str:
    pyperclip.copy(text)
    return f"Copied {len(text)} chars to clipboard"


async def shell_run(command: str) -> str:
    if settings.permission_mode == "read-only":
        return "Shell execution disabled in read-only mode"
    for blocked in settings.blocked_commands:
        if blocked.lower() in command.lower():
            return f"Command blocked: '{blocked}' matches a blocked command pattern"
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )
        out = result.stdout[-3000:] if result.stdout else ""
        err = result.stderr[-1000:] if result.stderr else ""
        return f"Exit code: {result.returncode}\nstdout:\n{out}\nstderr:\n{err}"
    except subprocess.TimeoutExpired:
        return "Command timed out after 30s"
    except Exception as e:
        return f"Shell error: {e}"
