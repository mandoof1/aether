import platform
import subprocess
import pyperclip
from aether.config import settings


async def get_active_window() -> str:
    if platform.system() != "Linux":
        return "unknown"
    try:
        result = subprocess.run(
            ["xdotool", "getactivewindow", "getwindowname"],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["qdbus", "org.kde.KWin", "/KWin", "org.kde.KWin.getWindowInfo", ""],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()[:200]
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["hyprctl", "activewindow", "-j"],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            return data.get("title", "unknown")
    except Exception:
        pass
    return "unknown (Wayland)"


async def build_context() -> str:
    clip = pyperclip.paste()
    ctx = f"""OS: {platform.system()} {platform.release()}
Arch: {platform.machine()}
Hostname: {platform.node()}
Active Window: {await get_active_window()}
Clipboard: {'(empty)' if not clip else clip[:200]}
"""
    return ctx
